"""A retained misconception board: scoped capabilities plus compare-and-swap writes."""

import hashlib
import secrets
from typing import Literal
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import JSON, Column, Integer, MetaData, String, Table, insert, select, update

from .delegation import GrantIn
from .corpus import PilotError
from .lab_contracts import Operation, verify_result
from .schemas import StrictModel


metadata = MetaData()
boards = Table("misconception_boards", metadata,
               Column("id", String, primary_key=True),
               Column("capability_hash", String, nullable=False),
               Column("revision", Integer, nullable=False),
               Column("record", JSON, nullable=False))


class BoardIn(StrictModel):
    allow_draft_preview: bool = Field(default=False, strict=True)


class ContributeIn(StrictModel):
    role: Literal["explanation", "practice"]
    expected_revision: int = Field(ge=0, le=20, strict=True)


class BoardOut(StrictModel):
    id: UUID
    revision: int
    misconception: str
    contributions: dict[str, dict]
    corpus_sha256: str
    qualification: str = "One retained VLAN misconception; local board capability, not learner identity."


class CreatedBoard(BoardOut):
    token: str


def initialize(store):
    metadata.create_all(store.engine)


def create_board(store, request):
    if not request.allow_draft_preview:
        raise HTTPException(403, "DRAFT_PREVIEW_APPROVAL_REQUIRED")
    identity, token = str(uuid4()), secrets.token_urlsafe(32)
    row = {"misconception": "Putting ports in different VLANs encrypts their traffic.",
           "contributions": {},
           "corpus_sha256": store.snapshot()["metadata"]["corpus_sha256"]}
    with store.engine.begin() as connection:
        connection.execute(insert(boards).values(id=identity, revision=0, record=row,
                           capability_hash=hashlib.sha256(token.encode()).hexdigest()))
    return CreatedBoard(id=identity, revision=0, token=token, **row)


def read_board(store, identity, authorization):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "BOARD_CAPABILITY_REQUIRED")
    digest = hashlib.sha256(authorization[7:].encode()).hexdigest()
    with store.engine.connect() as connection:
        row = connection.execute(select(boards).where(boards.c.id == str(identity))).mappings().first()
    if row is None or not secrets.compare_digest(digest, row["capability_hash"]):
        raise HTTPException(403, "BOARD_SCOPE_DENIED")
    if not isinstance(row["record"], dict):
        raise PilotError("BOARD_OUTPUT_INVALID")
    try:
        result = BoardOut.model_validate({**row["record"], "id": row["id"], "revision": row["revision"]})
    except ValueError as exc:
        raise PilotError("BOARD_OUTPUT_INVALID") from exc
    if result.corpus_sha256 != store.snapshot()["metadata"]["corpus_sha256"]:
        raise HTTPException(409, "BOARD_SOURCE_STALE")
    if not 0 <= result.revision <= 20 or not set(result.contributions) <= {"explanation", "practice"}:
        raise PilotError("BOARD_OUTPUT_INVALID")
    for role, value in result.contributions.items():
        operation = Operation(name="read_lesson" if role == "explanation" else "list_practice",
                              arguments={"document_id": "network-access-vlans"})
        if value.get("operation") != operation.model_dump() or not isinstance(value.get("evidence"), dict):
            raise PilotError("BOARD_OUTPUT_INVALID")
        verify_result(store, operation, value["evidence"])
    return result


async def contribute(store, children, identity, request, authorization):
    current = read_board(store, identity, authorization)
    if current.revision != request.expected_revision:
        raise HTTPException(409, "BOARD_REVISION_CONFLICT")
    if current.revision >= 20:
        raise HTTPException(409, "BOARD_REVISION_LIMIT")
    operation = Operation(name="read_lesson" if request.role == "explanation" else "list_practice",
                          arguments={"document_id": "network-access-vlans"})
    child = await children.respond(request.role, GrantIn(
        operation=operation, allowed_tool=operation.name, resource="network-access-vlans",
        allow_draft_preview=True))
    if child.role != request.role or child.operation != operation:
        raise PilotError("SPECIALIST_OUTPUT_INVALID")
    value = verify_result(store, operation, child.result)
    current.contributions[request.role] = {"operation": operation.model_dump(), "evidence": value}
    record = current.model_dump(mode="json", exclude={"id", "revision", "qualification"})
    with store.engine.begin() as connection:
        changed = connection.execute(update(boards).where(
            boards.c.id == str(identity), boards.c.revision == request.expected_revision
        ).values(revision=request.expected_revision + 1, record=record))
        if changed.rowcount != 1:
            raise HTTPException(409, "BOARD_REVISION_CONFLICT")
    return BoardOut(id=identity, revision=request.expected_revision + 1, **record)
