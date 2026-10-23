import os

import httpx

from .corpus import PilotError
from .delegation import TutorOut, admission
from .lab_contracts import verify_result


class Supervisor:
    async def run(self, request):
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(os.environ.get(
                    "SUPERVISOR_URL", "http://supervisor-agent:8006") + "/delegate",
                    json=request.model_dump())
                response.raise_for_status()
            return TutorOut.model_validate(response.json())
        except httpx.HTTPError as exc:
            raise PilotError("SUPERVISOR_UNAVAILABLE") from exc
        except ValueError as exc:
            raise PilotError("SUPERVISOR_OUTPUT_INVALID") from exc


def verify_team(store, request, output):
    plan, reason = admission(request)
    if output.policy != "supervisor" or output.operations != plan or output.calls > request.max_calls:
        raise PilotError("SUPERVISOR_OUTPUT_INVALID")
    if reason:
        expected_status = "abstained" if reason == "UNSUPPORTED_TASK" else "denied"
        if (output.status != expected_status or output.reason_code != reason
                or output.calls or output.delegations or output.results):
            raise PilotError("SUPERVISOR_OUTPUT_INVALID")
    elif output.status == "completed":
        if output.reason_code != "TASK_VERIFIED" or not (
                output.calls == output.delegations == len(plan) == len(output.results)):
            raise PilotError("SUPERVISOR_OUTPUT_INVALID")
    else:
        if (output.status != "failed" or len(output.results) >= len(plan)
                or output.delegations != len(output.results) + 1
                or output.calls not in (len(output.results), len(output.results) + 1)):
            raise PilotError("SUPERVISOR_OUTPUT_INVALID")
    if output.status != "failed" and output.calls_uncertain:
        raise PilotError("SUPERVISOR_OUTPUT_INVALID")
    if len(output.results) > output.calls:
        raise PilotError("SUPERVISOR_OUTPUT_INVALID")
    for operation, reply in zip(plan, output.results):
        verify_result(store, operation, reply)
    return output
