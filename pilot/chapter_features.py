from uuid import UUID

from fastapi import Header, HTTPException
from sqlalchemy import select

from . import capstone
from .authorization import authenticate, require, AttemptIn, AttemptOut, Principal, create_attempt, read_attempt
from .capabilities import read_lesson, list_practice
from .network_math import calculate_ipv4
from .evaluation import EvalIn, EvalOut
from .evaluation_client import run_evaluation
from .mcp_client import RemoteTools
from .operations import Operations, TraceOut
from .resilience_models import JobIn, JobOut, JobEvents
from .study_coach import BriefIn, BriefOut, build_brief

initialize = capstone.initialize
MCP_TOOLS = [read_lesson, list_practice, calculate_ipv4]


def register(app, database, compare_handler, feature_tools):
    jobs = Operations(database)
    def principal(authorization):
        return authenticate(database(), authorization)

    @app.get("/identity", response_model=Principal)
    def identity(authorization: str | None = Header(default=None)):
        return principal(authorization)

    @app.post("/coach/jobs", response_model=JobOut)
    async def start(request: JobIn, authorization: str | None = Header(default=None)):
        actor = principal(authorization)
        capstone.authorize(database(), actor, ("learner",), "job.start")
        if not jobs.admission(request):
            capstone.job_scope(database(), actor, request.request_id, create=True)
        result = await jobs.start(request)
        capstone.audit(database(), actor, "job.start", result.status)
        return result

    @app.get("/coach/jobs/{identity}", response_model=JobOut)
    async def result(identity: UUID, authorization: str | None = Header(default=None)):
        capstone.job_scope(database(), principal(authorization), identity)
        return await jobs.result(identity)

    @app.get("/coach/jobs/{identity}/events", response_model=JobEvents)
    async def events(identity: UUID, authorization: str | None = Header(default=None)):
        capstone.job_scope(database(), principal(authorization), identity)
        return await jobs.events(identity)

    @app.post("/coach/jobs/{identity}/brief", response_model=BriefOut)
    async def brief(identity: UUID, request: BriefIn, authorization: str | None = Header(default=None)):
        actor = principal(authorization)
        capstone.job_scope(database(), actor, identity)
        pack = await jobs.result(identity)
        if pack.status != "completed":
            raise HTTPException(409, "COACH_COMPLETED_PACK_REQUIRED")
        return await build_brief(database(), identity, request, pack)

    @app.get("/coach/jobs/{identity}/trace", response_model=TraceOut)
    async def trace(identity: UUID, authorization: str | None = Header(default=None)):
        capstone.job_scope(database(), principal(authorization), identity)
        await jobs.result(identity)
        return jobs.trace(identity)

    @app.post("/coach/jobs/{identity}/cancel", response_model=JobOut)
    async def cancel(identity: UUID, authorization: str | None = Header(default=None)):
        capstone.job_scope(database(), principal(authorization), identity)
        return await jobs.cancel(identity)

    @app.post("/attempts", response_model=AttemptOut)
    async def attempt(request: AttemptIn, authorization: str | None = Header(default=None)):
        return await create_attempt(database(), principal(authorization), request, feature_tools or RemoteTools())

    @app.get("/attempts/{identity}", response_model=AttemptOut)
    def read(identity: UUID, authorization: str | None = Header(default=None)):
        return read_attempt(database(), identity, principal(authorization))

    @app.post("/approvals", response_model=capstone.ApprovalOut)
    def approval(request: capstone.ApprovalIn, authorization: str | None = Header(default=None)):
        return capstone.request_approval(database(), principal(authorization), request)

    @app.get("/approvals/{identity}", response_model=capstone.ApprovalOut)
    def get_approval(identity: UUID, authorization: str | None = Header(default=None)):
        return capstone.approval_row(database(), principal(authorization), identity)

    @app.post("/approvals/{identity}/decision", response_model=capstone.ApprovalOut)
    def decision(identity: UUID, request: capstone.DecisionIn, authorization: str | None = Header(default=None)):
        return capstone.decide(database(), principal(authorization), identity, request)

    @app.post("/approvals/{identity}/apply", response_model=capstone.ApprovalOut)
    def apply(identity: UUID, request: capstone.ApplyIn, authorization: str | None = Header(default=None)):
        return capstone.apply_grade(database(), principal(authorization), identity, request)

    @app.post("/release-evaluations", response_model=EvalOut)
    async def evaluate(request: EvalIn, authorization: str | None = Header(default=None)):
        capstone.authorize(database(), principal(authorization), ("instructor",), "evaluation.run")
        return await run_evaluation(database(), request, feature_tools)

    @app.get("/release-gates/{identity}")
    def gate(identity: UUID, authorization: str | None = Header(default=None)):
        capstone.authorize(database(), principal(authorization), ("instructor",), "release.read")
        return capstone.release_gate(database(), identity)

    @app.get("/audit")
    def audit(authorization: str | None = Header(default=None)):
        actor = principal(authorization)
        capstone.authorize(database(), actor, ("learner", "instructor"), "audit.read")
        condition = capstone.audits.c.tenant == actor.tenant
        if actor.role == "learner":
            condition &= capstone.audits.c.actor == actor.subject
        with database().engine.connect() as connection:
            return [dict(row) for row in connection.execute(select(capstone.audits)
                    .where(condition).order_by(capstone.audits.c.recorded_at.desc()).limit(50)).mappings()]
