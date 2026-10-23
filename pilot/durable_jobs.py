"""Internal durable-job service shared by operations and scoped capstone APIs."""

import asyncio
from datetime import timedelta
import os
from uuid import UUID

from fastapi import HTTPException
from temporalio.api.enums.v1 import EventType
from temporalio.client import Client, WorkflowExecutionStatus
from temporalio.common import WorkflowIDReusePolicy
from temporalio.exceptions import WorkflowAlreadyStartedError
from temporalio.service import RPCError, RPCStatusCode

from .corpus import PilotError
from .job_commands import fingerprint, lose_ack_once, read_command, record_intent
from .lab_contracts import Operation, validate_operation, verify_result
from .resilience_models import JobIn, JobOut, JobEvents


class DurableJobs:
    def __init__(self, store, engine=None):
        self.store, self.engine = store, engine

    async def client(self):
        if self.engine is not None:
            return self.engine
        try:
            return await asyncio.wait_for(Client.connect(os.environ.get(
                "TEMPORAL_ADDRESS", "temporal:7233")), timeout=5)
        except (RuntimeError, RPCError, OSError, TimeoutError) as error:
            raise PilotError("TEMPORAL_UNAVAILABLE") from error

    async def describe(self, identity):
        handle = (await self.client()).get_workflow_handle("recoverable-pack-"+str(identity))
        try:
            return handle, await handle.describe(rpc_timeout=timedelta(seconds=5))
        except RPCError as error:
            if error.status == RPCStatusCode.NOT_FOUND:
                return handle, None
            raise PilotError("TEMPORAL_UNAVAILABLE") from error

    @staticmethod
    def admission(request):
        if not request.allow_draft_preview:
            return "DRAFT_PREVIEW_APPROVAL_REQUIRED"
        if request.max_tasks != 3:
            return "TASK_BUDGET_EXHAUSTED"
        try:
            validate_operation(Operation(name="calculate_ipv4", arguments={"cidr": request.cidr}))
        except PilotError:
            return "INVALID_JOB_ARGUMENTS"
        return None

    async def start(self, request: JobIn) -> JobOut:
        reason = self.admission(request)
        if reason:
            return JobOut(status="denied", reason_code=reason)
        row = record_intent(self.store(), request)
        replayed = False
        try:
            handle = await (await self.client()).start_workflow(
                "RecoverablePack", row["request"], id="recoverable-pack-"+str(request.request_id),
                task_queue="ccna-recoverable-packs", id_reuse_policy=WorkflowIDReusePolicy.REJECT_DUPLICATE,
                execution_timeout=timedelta(minutes=5),
                memo={"fingerprint": row["fingerprint"]}, rpc_timeout=timedelta(seconds=5))
            run_id = handle.first_execution_run_id
        except WorkflowAlreadyStartedError:
            _, info = await self.describe(request.request_id)
            if info is None or (await info.memo()).get("fingerprint") != row["fingerprint"]:
                raise PilotError("JOB_ENGINE_IDENTITY_MISMATCH")
            run_id, replayed = info.run_id, True
        except RPCError as error:
            raise PilotError("START_OUTCOME_UNCERTAIN") from error
        if request.fixture == "reply-lost" and lose_ack_once(self.store(), request.request_id):
            raise HTTPException(503, "START_ACK_LOST")
        return JobOut(status="running", reason_code="EXISTING_EXECUTION" if replayed else "JOB_ACCEPTED",
                      workflow_id="recoverable-pack-"+str(request.request_id), run_id=run_id, replayed=replayed)

    async def result(self, identity: UUID) -> JobOut:
        row = read_command(self.store(), identity)
        handle, info = await self.describe(identity)
        if info is None:
            return JobOut(status="pending", reason_code="INTENT_RECORDED_START_NOT_OBSERVED", workflow_id=handle.id)
        if (await info.memo()).get("fingerprint") != row["fingerprint"]:
            raise PilotError("JOB_ENGINE_IDENTITY_MISMATCH")
        if info.status == WorkflowExecutionStatus.RUNNING:
            return JobOut(status="running", reason_code="JOB_RUNNING", workflow_id=handle.id, run_id=info.run_id)
        if info.status != WorkflowExecutionStatus.COMPLETED:
            return JobOut(status="cancelled" if info.status == WorkflowExecutionStatus.CANCELED else "failed",
                          reason_code="ENGINE_"+info.status.name, workflow_id=handle.id, run_id=info.run_id)
        try:
            output = JobOut.model_validate(await asyncio.wait_for(handle.result(), timeout=5))
            payload = row["request"]
            if (fingerprint(payload) != row["fingerprint"] or
                    self.store().snapshot()["metadata"]["corpus_sha256"] != payload["corpus_sha256"]):
                raise PilotError("JOB_SOURCE_OR_INTENT_CHANGED")
            if (output.status not in ("completed", "failed") or len(output.results) != len(output.attempts)
                    or any(type(n) is not int or not 1 <= n <= 3 for n in output.attempts)
                    or (output.status == "completed" and (
                        len(output.results) != 3 or output.reason_code != "RECOVERED_PACK_VERIFIED"))
                    or (output.status == "failed" and len(output.results) >= 3)):
                raise ValueError("Invalid activity inventory")
            for name, value in zip(("read_lesson", "list_practice", "calculate_ipv4"), output.results):
                verify_result(self.store(), Operation(name=name, arguments=(
                    {"cidr": payload["cidr"]} if name == "calculate_ipv4"
                    else {"document_id": payload["document_id"]})), value)
            return output.model_copy(update={"workflow_id": handle.id, "run_id": info.run_id})
        except (ValueError, TimeoutError) as error:
            raise PilotError("JOB_OUTPUT_INVALID") from error
        except RPCError as error:
            raise PilotError("TEMPORAL_UNAVAILABLE") from error

    async def events(self, identity: UUID) -> JobEvents:
        read_command(self.store(), identity)
        handle, info = await self.describe(identity)
        if info is None:
            return JobEvents(workflow_id=handle.id, events=[], pending_attempts=[])
        try:
            history = await asyncio.wait_for(handle.fetch_history(), timeout=5)
        except (RPCError, TimeoutError) as error:
            raise PilotError("TEMPORAL_UNAVAILABLE") from error
        return JobEvents(workflow_id=handle.id,
                        events=[EventType.Name(event.event_type) for event in history.events],
                        pending_attempts=[item.attempt for item in info.raw_description.pending_activities])
