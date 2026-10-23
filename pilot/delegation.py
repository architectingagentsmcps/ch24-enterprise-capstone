"""Deterministic task delegation with independently enforced child scopes."""

import logging
import os
import secrets
from typing import Literal

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
import httpx
from pydantic import Field

from .capabilities import LessonID
from .corpus import PilotError
from .lab_contracts import Operation, execute, validate_operation, verify_result
from .mcp_client import RemoteTools
from .schemas import StrictModel
from .store import default_store


logger = logging.getLogger(__name__)
Role = Literal["explanation", "practice", "calculation"]
Policy = Literal["workflow", "router", "supervisor"]
TOOLS = {"explanation": "read_lesson", "practice": "list_practice",
         "calculation": "calculate_ipv4"}
ROLES = {value: key for key, value in TOOLS.items()}


class TutorIn(StrictModel):
    goal: Literal["explanation", "practice", "calculation", "pack", "unsupported"] = "pack"
    document_id: LessonID = "network-access-vlans"
    cidr: str = Field(default="192.0.2.70/26", min_length=3, max_length=43)
    allow_draft_preview: bool = Field(default=False, strict=True)
    max_calls: int = Field(default=3, ge=0, le=3, strict=True)
    fixture: Literal["base", "wrong-scope", "second-wrong-scope"] = "base"


class GrantIn(StrictModel):
    operation: Operation
    allowed_tool: str = Field(min_length=1, max_length=40)
    resource: str = Field(min_length=1, max_length=80)
    allow_draft_preview: bool = Field(strict=True)
    max_calls: int = Field(default=1, ge=0, le=1, strict=True)


class ChildOut(StrictModel):
    role: Role
    operation: Operation
    result: dict


class TutorOut(StrictModel):
    policy: Policy
    status: Literal["completed", "denied", "abstained", "failed"]
    reason_code: str
    calls: int = Field(ge=0, le=3)
    delegations: int = Field(ge=0, le=3)
    calls_uncertain: bool = False
    operations: list[Operation]
    results: list[dict]
    events: list[str]
    qualification: str = "Deterministic retained tasks; service capabilities are not learner IAM."


def operations(request):
    lesson = {"document_id": request.document_id}
    if request.goal == "pack":
        return [Operation(name=TOOLS[role], arguments=(
            {"cidr": request.cidr} if role == "calculation" else lesson)) for role in TOOLS]
    if request.goal == "unsupported":
        return []
    return [Operation(name=TOOLS[request.goal], arguments=(
        {"cidr": request.cidr} if request.goal == "calculation" else lesson))]


def admission(request):
    plan = operations(request)
    if request.goal == "unsupported":
        return plan, "UNSUPPORTED_TASK"
    if not request.allow_draft_preview:
        return plan, "DRAFT_PREVIEW_APPROVAL_REQUIRED"
    if len(plan) > request.max_calls:
        return plan, "CALL_BUDGET_EXHAUSTED"
    try:
        for operation in plan:
            validate_operation(operation)
    except PilotError:
        return plan, "INVALID_TASK_ARGUMENTS"
    return plan, None


def resource(operation):
    return str(operation.arguments["cidr" if operation.name == "calculate_ipv4" else "document_id"])


def candidate_plan(request, policy):
    if policy == "workflow":
        plan = []
        if request.goal in ("explanation", "pack"):
            plan.append(Operation(name="read_lesson", arguments={"document_id": request.document_id}))
        if request.goal in ("practice", "pack"):
            plan.append(Operation(name="list_practice", arguments={"document_id": request.document_id}))
        if request.goal in ("calculation", "pack"):
            plan.append(Operation(name="calculate_ipv4", arguments={"cidr": request.cidr}))
        return plan
    routes = {"explanation": ("explanation",), "practice": ("practice",),
              "calculation": ("calculation",), "pack": tuple(TOOLS), "unsupported": ()}
    return [Operation(name=TOOLS[role], arguments=(
        {"cidr": request.cidr} if role == "calculation" else {"document_id": request.document_id}))
        for role in routes[request.goal]]


class Children:
    async def respond(self, role, grant):
        token = os.environ.get(role.upper() + "_TOKEN", "")
        if len(token) < 32:
            raise PilotError("SERVICE_CAPABILITY_UNCONFIGURED")
        address = os.environ.get(role.upper() + "_URL", f"http://{role}-agent:8005")
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(address + "/respond", json=grant.model_dump(),
                                             headers={"Authorization": "Bearer " + token})
                if response.status_code == 403:
                    raise PilotError("DELEGATED_SCOPE_DENIED")
                response.raise_for_status()
            return ChildOut.model_validate(response.json())
        except httpx.HTTPError as exc:
            raise PilotError("SPECIALIST_UNAVAILABLE") from exc
        except ValueError as exc:
            raise PilotError("SPECIALIST_OUTPUT_INVALID") from exc


async def run_tutor(store, tools, children, request, policy="supervisor"):
    plan, reason = admission(request)
    output = TutorOut(policy=policy, status="denied", reason_code=reason or "TASK_ADMITTED",
                      calls=0, delegations=0, operations=plan, results=[], events=["task-checked"])
    if reason:
        if reason == "UNSUPPORTED_TASK":
            output.status = "abstained"
        return output
    candidate = candidate_plan(request, policy)
    if candidate != plan:
        raise PilotError("CANDIDATE_TASK_MISMATCH")
    for operation in plan:
        role = ROLES[operation.name]
        try:
            if policy == "supervisor":
                if request.fixture == "wrong-scope" or (
                        request.fixture == "second-wrong-scope" and operation.name == "list_practice"):
                    role = "practice" if role == "explanation" else "explanation"
                grant = GrantIn(operation=operation, allowed_tool=operation.name,
                                resource=resource(operation), allow_draft_preview=True)
                output.delegations += 1
                output.events.append(role + ":delegated")
                child = await children.respond(role, grant)
                output.calls += 1
                if child.role != ROLES[operation.name] or child.operation != operation:
                    raise PilotError("SPECIALIST_OUTPUT_INVALID")
                value = verify_result(store, operation, child.result)
            else:
                # Both simpler policies use the same admitted task/output contract.
                output.calls += 1
                output.events.append(policy + ":" + role + ":dispatched")
                value = await execute(store, tools, operation)
            output.results.append(value)
            output.events.append(role + ":verified")
        except PilotError as exc:
            output.status, output.reason_code = "failed", exc.code
            output.calls_uncertain = policy == "supervisor" and exc.code in (
                "SPECIALIST_UNAVAILABLE", "SPECIALIST_OUTPUT_INVALID")
            output.events.append(role + ":failed")
            return output
    output.status, output.reason_code = "completed", "TASK_VERIFIED"
    return output


def specialist_app(role, store=None, tools=None, token=None):
    app = FastAPI(title=f"CCNA {role} reference specialist")
    database = lambda: store if store is not None else default_store()

    @app.exception_handler(PilotError)
    async def failed(request, exc):
        logger.error("Specialist failed (%s)", exc.code)
        return JSONResponse(status_code=503, content={"detail": exc.code})

    @app.get("/ready")
    def ready():
        database().snapshot()
        if len(token if token is not None else os.environ.get(role.upper() + "_TOKEN", "")) < 32:
            raise HTTPException(503, "SERVICE_CAPABILITY_UNCONFIGURED")
        return {"status": "ready"}

    @app.post("/respond", response_model=ChildOut)
    async def respond(grant: GrantIn, authorization: str | None = Header(default=None)):
        expected = token if token is not None else os.environ.get(role.upper() + "_TOKEN", "")
        if len(expected) < 32:
            raise HTTPException(503, "SERVICE_CAPABILITY_UNCONFIGURED")
        if authorization is None:
            raise HTTPException(401, "SERVICE_CAPABILITY_REQUIRED")
        if not secrets.compare_digest(authorization.encode(), ("Bearer " + expected).encode()):
            raise HTTPException(403, "SERVICE_CAPABILITY_DENIED")
        if (grant.allowed_tool != TOOLS[role] or grant.operation.name != TOOLS[role]
                or grant.max_calls != 1 or not grant.allow_draft_preview):
            raise HTTPException(403, "DELEGATED_SCOPE_DENIED")
        validate_operation(grant.operation)
        if grant.resource != resource(grant.operation):
            raise HTTPException(403, "DELEGATED_RESOURCE_DENIED")
        result = await execute(database(), tools or RemoteTools(), grant.operation)
        return ChildOut(role=role, operation=grant.operation, result=result)

    return app
