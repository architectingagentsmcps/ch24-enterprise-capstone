from typing import Literal

from pydantic import Field, field_validator

from .corpus import PilotError
from .network_math import subnet
from .schemas import StrictModel


def initialize(store):
    """Most chapters introduce no additional durable tables."""


class CIDRIn(StrictModel):
    cidr: str = Field(min_length=3, max_length=43)

    @field_validator("cidr")
    @classmethod
    def validate_cidr(cls, value):
        subnet(value)
        return value


class SubnetResult(StrictModel):
    input: str
    network: str
    prefix: int = Field(strict=True, ge=0, le=32)
    netmask: str
    first_host: str
    last_host: str
    broadcast: str | None
    usable_hosts: int = Field(strict=True, ge=1, le=4294967294)
    interpretation: Literal["ordinary broadcast subnet", "point-to-point link", "host route"]


class SubnetOut(StrictModel):
    status: Literal["completed"]
    result: SubnetResult


async def validated_subnet(cidr, tools):
    expected = subnet(cidr)
    reply = await tools.call("calculate_ipv4", {"cidr": cidr})
    try:
        result = SubnetOut.model_validate(reply)
    except ValueError as exc:
        raise PilotError("TOOL_OUTPUT_INVALID") from exc
    if result.result.model_dump() != expected:
        raise PilotError("TOOL_OUTPUT_INVALID")
    return result
