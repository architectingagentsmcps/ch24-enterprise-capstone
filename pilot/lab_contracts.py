"""Shared source/arithmetic contracts; neither routing nor planning grants authority."""

from pydantic import JsonValue

from .capabilities import LessonIn, LessonOut, lesson_result
from .corpus import PilotError
from .lab_support import CIDRIn, SubnetOut
from .network_math import subnet
from .schemas import StrictModel


class Operation(StrictModel):
    name: str
    arguments: dict[str, JsonValue]


INPUTS = {"read_lesson": LessonIn, "list_practice": LessonIn, "calculate_ipv4": CIDRIn}
FACTS = {
    "network-access-vlans": "A VLAN is a logical Layer 2 broadcast domain.",
    "ipv4-subnetting": "An IPv4 address has 32 bits.",
    "routing-decisions": "For ordinary destination-based IP forwarding, the router selects the matching\n"
                         "installed route with the longest prefix.",
    "dhcp-and-dns": "DHCP can supply a host with an address lease and other network settings.",
    "access-control-lists": "An ordinary ordered IPv4 access control list evaluates entries in order until\n"
                            "the first matching entry determines the permit or deny decision.",
    "rest-and-json": "JSON is one possible representation format,\nnot an authorization mechanism "
                     "or a guarantee that an API follows REST.",
}
QUESTIONS = {
    "network-access-vlans": "What is a VLAN?",
    "ipv4-subnetting": "How many bits does an IPv4 address have?",
    "routing-decisions": "How does a router choose a matching route?",
    "dhcp-and-dns": "What can DHCP supply?",
    "access-control-lists": "How does an ordered IPv4 ACL decide?",
    "rest-and-json": "Is JSON an authorization mechanism?",
}


def validate_operation(operation):
    model = INPUTS.get(operation.name)
    if model is None:
        raise PilotError("UNKNOWN_PLAN_TOOL")
    try:
        return model.model_validate(operation.arguments).model_dump()
    except (ValueError, PilotError) as exc:
        raise PilotError("INVALID_PLAN_ARGUMENTS") from exc


def verify_result(store, operation, reply):
    arguments = validate_operation(operation)
    try:
        if operation.name == "calculate_ipv4":
            result = SubnetOut.model_validate(reply).model_dump()
            if result["result"] != subnet(arguments["cidr"]):
                raise ValueError("Arithmetic mismatch")
        else:
            result = LessonOut.model_validate(reply).model_dump()
            if result != lesson_result(store, arguments["document_id"],
                                       practice=operation.name == "list_practice"):
                raise ValueError("Source mismatch")
    except ValueError as exc:
        raise PilotError("TOOL_OUTPUT_INVALID") from exc
    return result


async def execute(store, tools, operation):
    arguments = validate_operation(operation)
    reply = await tools.call(operation.name, arguments)
    return verify_result(store, operation, reply)
