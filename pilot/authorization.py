"""Local issued-capability identities; role and tenant never come from request bodies."""

import hashlib
import os
from typing import Literal
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import JSON, Column, Integer, MetaData, String, Table, insert, select, update

from .lab_contracts import Operation, execute
from .schemas import StrictModel


PRINCIPALS = {
    "LEARNER_BLUE": ("maya", "blue", "learner"),
    "PEER_BLUE": ("jamal", "blue", "learner"),
    "LEARNER_GREEN": ("lee", "green", "learner"),
    "INSTRUCTOR_BLUE": ("instructor", "blue", "instructor"),
    "SERVICE_BLUE": ("service", "blue", "service"),
}
metadata = MetaData()
principals = Table("issued_principals", metadata,
                   Column("token_hash", String, primary_key=True), Column("record", JSON, nullable=False))
records = Table("scoped_practice", metadata, Column("id", String, primary_key=True),
                Column("tenant", String, nullable=False), Column("owner", String, nullable=False),
                Column("revision", Integer, nullable=False), Column("record", JSON, nullable=False))


class Principal(StrictModel):
    subject: str
    tenant: str
    role: Literal["learner", "instructor", "service"]


class AttemptIn(StrictModel):
    answer: Literal["yes", "no"] = "no"
    allow_draft_preview: bool = Field(default=False, strict=True)


class GradeIn(StrictModel):
    score: int = Field(ge=0, le=1, strict=True)
    expected_revision: int = Field(ge=0, le=50, strict=True)


class AttemptOut(StrictModel):
    id: UUID
    tenant: str
    owner: str
    revision: int
    answer: Literal["yes", "no"]
    score: int | None
    source_sha256: str
    question: str = "Does placing ports in different VLANs encrypt their traffic?"
    qualification: str = "Original retained draft exercise; local issued capabilities, not production identity."


class ServiceOut(StrictModel):
    tenant: str
    role: Literal["service"]
    status: Literal["ready"]
    learner_records_exposed: Literal[False] = False


def initialize(store):
    if os.environ.get("CAPSTONE_AUTH_MODE", "issued") == "oidc":
        metadata.create_all(store.engine)
        return
    configured = []
    for label, (subject, tenant, role) in PRINCIPALS.items():
        token = os.environ.get(label + "_TOKEN", "")
        if len(token) < 32:
            raise ValueError("Configure a private issued capability for " + label)
        configured.append({"token_hash": hashlib.sha256(token.encode()).hexdigest(),
                           "record": {"subject": subject, "tenant": tenant, "role": role}})
    if len({row["token_hash"] for row in configured}) != len(configured):
        raise ValueError("Issued capabilities must be distinct")
    metadata.create_all(store.engine)
    from sqlalchemy import delete
    with store.engine.begin() as connection:
        connection.execute(delete(principals))
        connection.execute(insert(principals), configured)


def authenticate(store, authorization):
    mode = os.environ.get("CAPSTONE_AUTH_MODE", "issued")
    if mode == "oidc":
        from .production_identity import actor
        principal = actor.get()
        if principal is None:
            raise HTTPException(401, "OIDC_CONTEXT_REQUIRED")
        return principal
    if mode != "issued":
        raise ValueError("Unsupported CAPSTONE_AUTH_MODE")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "ISSUED_CAPABILITY_REQUIRED")
    digest = hashlib.sha256(authorization[7:].encode()).hexdigest()
    with store.engine.connect() as connection:
        value = connection.execute(select(principals.c.record).where(
            principals.c.token_hash == digest)).scalar_one_or_none()
    if value is None:
        raise HTTPException(403, "ISSUED_CAPABILITY_DENIED")
    return Principal.model_validate(value)


def require(principal, roles):
    if principal.role not in roles:
        raise HTTPException(403, "ROLE_DENIED")


def read_attempt(store, identity, principal):
    require(principal, ("learner", "instructor"))
    condition = (records.c.id == str(identity)) & (records.c.tenant == principal.tenant)
    if principal.role == "learner":
        condition &= records.c.owner == principal.subject
    with store.engine.connect() as connection:
        row = connection.execute(select(records).where(condition)).mappings().first()
    if row is None:
        raise HTTPException(403, "RECORD_SCOPE_DENIED")
    result = AttemptOut(id=row["id"], tenant=row["tenant"], owner=row["owner"],
                        revision=row["revision"], **row["record"])
    if os.environ.get("CAPSTONE_AUTH_MODE", "issued") == "oidc":
        result.qualification = "Original retained draft exercise; local OIDC rehearsal, not production sign-off."
    return result


async def create_attempt(store, principal, request, tools):
    require(principal, ("learner",))
    if not request.allow_draft_preview:
        raise HTTPException(403, "DRAFT_PREVIEW_APPROVAL_REQUIRED")
    source = await execute(store, tools, Operation(name="list_practice", arguments={
        "document_id": "network-access-vlans"}))
    identity = str(uuid4())
    value = {"answer": request.answer, "score": None, "source_sha256": source["source_sha256"]}
    with store.engine.begin() as connection:
        connection.execute(insert(records).values(id=identity, tenant=principal.tenant,
                           owner=principal.subject, revision=0, record=value))
    return read_attempt(store, identity, principal)


def grade_attempt(store, identity, principal, request):
    require(principal, ("instructor",))
    current = read_attempt(store, identity, principal)
    if current.revision != request.expected_revision or current.revision >= 50:
        raise HTTPException(409, "GRADE_REVISION_CONFLICT")
    value = current.model_dump(include={"answer", "score", "source_sha256"})
    value["score"] = request.score
    with store.engine.begin() as connection:
        changed = connection.execute(update(records).where(
            records.c.id == str(identity), records.c.tenant == principal.tenant,
            records.c.revision == request.expected_revision
        ).values(revision=current.revision + 1, record=value))
        if changed.rowcount != 1:
            raise HTTPException(409, "GRADE_REVISION_CONFLICT")
    return read_attempt(store, identity, principal)
