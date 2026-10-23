"""Two durable admission slots, bounded traces and actual Temporal cancellation."""

from uuid import UUID
from typing import Literal
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import Column, Integer, MetaData, String, Table, insert, select, update
from temporalio.service import RPCError

from .corpus import PilotError
from .durable_jobs import DurableJobs
from .job_commands import commands, initialize as init_commands, record_intent
from .resilience_models import JobIn, JobOut
from .telemetry import initialize as init_traces, read_trace, span
from .schemas import StrictModel


class SpanOut(StrictModel):
    id: str
    trace_id: str
    parent_id: str | None
    component: str
    operation: str
    status: str
    elapsed_ms: float
    attempt: int
    recorded_at: float


class TraceOut(StrictModel):
    trace_id: str
    spans: list[SpanOut]
    max_active_jobs: Literal[2]
    max_attempts_per_activity: Literal[3]
    provider_calls: Literal[0]
    provider_cost: Literal[0]
    cost_scope: str
    retention: str
    qualification: str

metadata = MetaData()
slots = Table("operation_slots", metadata, Column("id", Integer, primary_key=True),
              Column("job_id", String, nullable=True, unique=True))


def initialize(store):
    init_commands(store)
    init_traces(store)
    metadata.create_all(store.engine)
    with store.engine.begin() as connection:
        present = set(connection.execute(select(slots.c.id)).scalars())
        for identity in (0, 1):
            if identity not in present:
                connection.execute(insert(slots).values(id=identity, job_id=None))


def release(store, identity):
    with store.engine.begin() as connection:
        connection.execute(update(slots).where(slots.c.job_id == str(identity)).values(job_id=None))


def claim(store, identity):
    with store.engine.begin() as connection:
        connection.execute(select(commands.c.id).where(commands.c.id == str(identity)).with_for_update()).scalar_one()
        if connection.execute(select(slots.c.id).where(slots.c.job_id == str(identity))).first():
            return
        for index in (0, 1):
            changed = connection.execute(update(slots).where(
                slots.c.id == index, slots.c.job_id.is_(None)).values(job_id=str(identity)))
            if changed.rowcount == 1:
                return
    raise HTTPException(429, "ACTIVE_JOB_LIMIT_RECONCILE_OR_CANCEL")


class Operations(DurableJobs):
    async def start(self, request: JobIn) -> JobOut:
        if self.admission(request):
            return await super().start(request)
        record_intent(self.store(), request)
        with self.store().engine.connect() as connection:
            active = list(connection.execute(select(slots.c.job_id).where(
                slots.c.job_id.is_not(None))).scalars())
        for identity in active:
            await self.result(UUID(identity))
        claim(self.store(), request.request_id)
        with span(self.store(), request.request_id.hex, "api", "job.start"):
            result = await super().start(request)
        if result.replayed:
            result = (await self.result(request.request_id)).model_copy(update={"replayed": True})
        return result.model_copy(update={"trace_id": request.request_id.hex})

    async def result(self, identity: UUID) -> JobOut:
        result = await super().result(identity)
        if result.status in ("completed", "failed", "cancelled"):
            release(self.store(), identity)
        return result.model_copy(update={"trace_id": identity.hex})

    async def cancel(self, identity: UUID) -> JobOut:
        current = await self.result(identity)
        if current.status in ("completed", "failed", "cancelled"):
            return current
        handle, info = await self.describe(identity)
        if info is None:
            raise HTTPException(409, "START_NOT_CONFIRMED_RECONCILE")
        try:
            with span(self.store(), identity.hex, "api", "job.cancel"):
                await handle.cancel(rpc_timeout=timedelta(seconds=5))
        except RPCError as error:
            raise PilotError("CANCEL_OUTCOME_UNCERTAIN") from error
        return current.model_copy(update={"reason_code": "CANCELLATION_REQUESTED"})

    def trace(self, identity: UUID) -> TraceOut:
        return TraceOut.model_validate({"trace_id": identity.hex, "spans": read_trace(self.store(), identity.hex),
                "max_active_jobs": 2, "max_attempts_per_activity": 3,
                "provider_calls": 0, "provider_cost": 0,
                "cost_scope": "Deterministic provider usage only; hosting and human cost excluded",
                "retention": "Explicit purge of operational spans; durable intent/audit retained separately",
                "qualification": "W3C-compatible local SQL instrumentation, not an OpenTelemetry collector or production SLO"})
