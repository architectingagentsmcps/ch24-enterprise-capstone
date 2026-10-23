from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError


@workflow.defn
class RecoverablePack:
    @workflow.run
    async def run(self, request: dict) -> dict:
        if (request.get("allow_draft_preview") is not True or type(request.get("max_tasks")) is not int
                or request["max_tasks"] != 3):
            return {"status": "denied", "reason_code": "WORKFLOW_ADMISSION_DENIED"}
        if request["fixture"] == "pause":
            await workflow.sleep(15)
        results, attempts = [], []
        for kind in ("explanation", "practice", "calculation"):
            try:
                value = await workflow.execute_activity(
                    "recoverable_part", {"kind": kind, "request": request},
                    start_to_close_timeout=timedelta(seconds=12),
                    schedule_to_close_timeout=timedelta(seconds=60),
                    retry_policy=RetryPolicy(maximum_attempts=3, initial_interval=timedelta(seconds=5),
                                             backoff_coefficient=2, maximum_interval=timedelta(seconds=10)))
                results.append(value["result"]); attempts.append(value["attempt"])
            except ActivityError as exc:
                return {"status": "failed", "reason_code": getattr(exc.cause, "type", "ACTIVITY_FAILED"),
                        "results": results, "attempts": attempts}
        return {"status": "completed", "reason_code": "RECOVERED_PACK_VERIFIED",
                "results": results, "attempts": attempts}
