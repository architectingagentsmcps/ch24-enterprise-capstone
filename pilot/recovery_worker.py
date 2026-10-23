import asyncio
import os

from temporalio import activity
from temporalio.client import Client
from temporalio.exceptions import ApplicationError
from temporalio.worker import Worker
from sqlalchemy.exc import SQLAlchemyError

from .corpus import PilotError
from .lab_contracts import Operation, execute
from .mcp_client import RemoteTools
from .recovery_workflow import RecoverablePack
from .resilience_models import JobIn
from .store import default_store
from .telemetry import span


@activity.defn
async def recoverable_part(value: dict) -> dict:
    try:
        request = JobIn.model_validate({k: v for k, v in value["request"].items() if k != "corpus_sha256"})
    except (ValueError, KeyError, TypeError) as exc:
        raise ApplicationError("Invalid activity request", type="ACTIVITY_ARGUMENTS_INVALID", non_retryable=True) from exc
    kinds = {"explanation": "read_lesson", "practice": "list_practice", "calculation": "calculate_ipv4"}
    if (not request.allow_draft_preview or request.max_tasks != 3 or value["kind"] not in kinds):
        raise ApplicationError("Activity admission denied", type="ACTIVITY_ADMISSION_DENIED", non_retryable=True)
    store = default_store()
    try:
        if store.snapshot()["metadata"]["corpus_sha256"] != value["request"]["corpus_sha256"]:
            raise PilotError("SOURCE_REVISION_CHANGED")
        with span(store, request.request_id.hex, "workflow-worker", kinds[value["kind"]],
                  attempt=activity.info().attempt):
            result = await execute(store, RemoteTools(), Operation(name=kinds[value["kind"]], arguments=(
                {"cidr": request.cidr} if value["kind"] == "calculation" else {"document_id": request.document_id})))
        return {"result": result, "attempt": activity.info().attempt}
    except PilotError as exc:
        raise ApplicationError("Read-only capability failed", type=exc.code,
                               non_retryable=exc.code != "TOOL_UNAVAILABLE") from exc
    except SQLAlchemyError as exc:
        raise ApplicationError("Activity database unavailable", type="DATABASE_UNAVAILABLE", non_retryable=True) from exc


async def main():
    client = await Client.connect(os.environ.get("TEMPORAL_ADDRESS", "temporal:7233"))
    async with Worker(client, task_queue="ccna-recoverable-packs", workflows=[RecoverablePack],
                      activities=[recoverable_part], max_concurrent_activities=3):
        async def health(reader, writer):
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\nConnection: close\r\n\r\nready")
            await writer.drain(); writer.close(); await writer.wait_closed()
        server = await asyncio.start_server(health, "0.0.0.0", 8007)
        async with server:
            await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())
