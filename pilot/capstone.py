"""Tenant-scoped orchestration, action-specific local instructor approval and honest release gates."""

from time import time
from typing import Literal
from uuid import UUID, uuid4

from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import JSON, Column, Float, Integer, MetaData, String, Table, insert, select, update, func
from sqlalchemy.exc import IntegrityError

from . import authorization
from .authorization import GradeIn, require, read_attempt
from .evaluation import read_run, initialize as init_evaluations
from .job_commands import fingerprint
from .operations import initialize as init_operations
from .schemas import StrictModel

metadata = MetaData()
owners = Table("coach_jobs", metadata, Column("id", String, primary_key=True),
               Column("tenant", String, nullable=False), Column("owner", String, nullable=False))
approvals = Table("grade_approvals", metadata, Column("id", String, primary_key=True),
                  Column("tenant", String, nullable=False), Column("owner", String, nullable=False),
                  Column("revision", Integer, nullable=False), Column("expires_at", Float, nullable=False),
                  Column("state", String, nullable=False), Column("action", JSON, nullable=False),
                  Column("digest", String, nullable=False))
audits = Table("security_audit", metadata, Column("id", String, primary_key=True),
               Column("tenant", String, nullable=False), Column("actor", String, nullable=False),
               Column("action", String, nullable=False), Column("outcome", String, nullable=False),
               Column("recorded_at", Float, nullable=False))


class ApprovalIn(StrictModel):
    attempt_id: UUID
    score: int = Field(ge=0, le=1, strict=True)
    expected_revision: int = Field(ge=0, le=49, strict=True)
    expires_in_seconds: int = Field(default=300, ge=1, le=300, strict=True)


class DecisionIn(StrictModel):
    decision: Literal["approved", "rejected"]
    expected_revision: int = Field(ge=0, le=2, strict=True)


class ApplyIn(StrictModel):
    action_digest: str = Field(pattern=r"^[0-9a-f]{64}$")


class ApprovalOut(StrictModel):
    id: UUID
    tenant: str
    owner: str
    revision: int
    expires_at: float
    state: Literal["pending", "approved", "rejected", "applied", "expired"]
    action: dict
    digest: str


def initialize(store):
    authorization.initialize(store)
    init_operations(store)
    init_evaluations(store)
    metadata.create_all(store.engine)


def audit(store, principal, action, outcome):
    with store.engine.begin() as connection:
        connection.execute(insert(audits).values(id=str(uuid4()), tenant=principal.tenant,
            actor=principal.subject, action=action, outcome=outcome, recorded_at=time()))


def authorize(store, principal, roles, action):
    if principal.role not in roles:
        audit(store, principal, action, "role-denied")
    require(principal, roles)


def job_scope(store, principal, identity, create=False):
    authorize(store, principal, ("learner",) if create else ("learner", "instructor"), "job.scope")
    if create:
        try:
            with store.engine.begin() as connection:
                connection.execute(insert(owners).values(id=str(identity), tenant=principal.tenant,
                                                        owner=principal.subject))
        except IntegrityError:
            with store.engine.connect() as connection:
                if connection.execute(select(owners.c.id).where(owners.c.id == str(identity))).first() is None:
                    raise
    with store.engine.connect() as connection:
        row = connection.execute(select(owners).where(owners.c.id == str(identity))).mappings().first()
    if (row is None or row["tenant"] != principal.tenant or
            ((create or principal.role == "learner") and row["owner"] != principal.subject)):
        audit(store, principal, "job.scope", "denied")
        raise HTTPException(403, "JOB_SCOPE_DENIED")
    return row


def approval_row(store, principal, identity):
    authorize(store, principal, ("learner", "instructor"), "approval.scope")
    condition = (approvals.c.id == str(identity)) & (approvals.c.tenant == principal.tenant)
    if principal.role == "learner":
        condition &= approvals.c.owner == principal.subject
    with store.engine.connect() as connection:
        row = connection.execute(select(approvals).where(condition)).mappings().first()
    if row is None:
        audit(store, principal, "approval.scope", "denied")
        raise HTTPException(403, "APPROVAL_SCOPE_DENIED")
    result = dict(row)
    if result["state"] in ("pending", "approved") and result["expires_at"] <= time():
        result["state"] = "expired"
    return ApprovalOut.model_validate(result)


def request_approval(store, principal, request):
    authorize(store, principal, ("learner",), "approval.request")
    current = read_attempt(store, request.attempt_id, principal)
    if current.revision != request.expected_revision:
        raise HTTPException(409, "GRADE_REVISION_CONFLICT")
    action = {"attempt_id": str(request.attempt_id), "score": request.score,
              "expected_revision": request.expected_revision}
    identity = str(uuid4())
    with store.engine.begin() as connection:
        connection.execute(insert(approvals).values(
            id=identity, tenant=principal.tenant, owner=principal.subject, revision=0,
            expires_at=time()+request.expires_in_seconds, state="pending", action=action,
            digest=fingerprint({"tenant": principal.tenant, "owner": principal.subject, **action})))
    audit(store, principal, "approval.request", "pending")
    return approval_row(store, principal, identity)


def decide(store, principal, identity, request):
    authorize(store, principal, ("instructor",), "approval.decide")
    current = approval_row(store, principal, identity)
    if current.state != "pending" or current.revision != request.expected_revision:
        raise HTTPException(409, "APPROVAL_STATE_CONFLICT")
    with store.engine.begin() as connection:
        changed = connection.execute(update(approvals).where(
            approvals.c.id == str(identity), approvals.c.revision == current.revision,
            approvals.c.state == "pending", approvals.c.expires_at > time()
        ).values(state=request.decision, revision=current.revision+1))
        if changed.rowcount != 1:
            raise HTTPException(409, "APPROVAL_STATE_CONFLICT")
    audit(store, principal, "approval.decide", request.decision)
    return approval_row(store, principal, identity)


def apply_grade(store, principal, identity, request):
    authorize(store, principal, ("instructor",), "grade.apply")
    current = approval_row(store, principal, identity)
    if current.digest != request.action_digest:
        audit(store, principal, "grade.apply", "digest-denied")
        raise HTTPException(409, "ACTION_DIGEST_MISMATCH")
    with store.engine.begin() as connection:
        row = connection.execute(select(approvals).where(approvals.c.id == str(identity))
                                 .with_for_update()).mappings().one()
        if row["state"] == "applied":
            return approval_row(store, principal, identity)
        if row["state"] != "approved" or row["expires_at"] <= time():
            raise HTTPException(409, "APPROVAL_NOT_EXECUTABLE")
        action = row["action"]
        digest = fingerprint({"tenant": row["tenant"], "owner": row["owner"], **action})
        if digest != row["digest"]:
            raise HTTPException(503, "APPROVAL_RECORD_INVALID")
        attempt = connection.execute(select(authorization.records).where(
            authorization.records.c.id == action["attempt_id"],
            authorization.records.c.tenant == principal.tenant,
            authorization.records.c.owner == row["owner"]).with_for_update()).mappings().first()
        if attempt is None or attempt["revision"] != action["expected_revision"]:
            raise HTTPException(409, "GRADE_REVISION_CONFLICT")
        now = (func.extract("epoch", func.clock_timestamp())
               if store.engine.dialect.name == "postgresql" else time())
        changed = connection.execute(update(authorization.records).where(
            authorization.records.c.id == action["attempt_id"],
            authorization.records.c.revision == action["expected_revision"],
            row["expires_at"] > now).values(
                revision=attempt["revision"]+1, record={**attempt["record"], "score": action["score"]}))
        if changed.rowcount != 1:
            raise HTTPException(409, "GRADE_REVISION_CONFLICT")
        connection.execute(update(approvals).where(approvals.c.id == str(identity)).values(
            state="applied", revision=row["revision"]+1))
    audit(store, principal, "grade.apply", "applied")
    return approval_row(store, principal, identity)


def release_gate(store, evaluation_id):
    report = read_run(store, evaluation_id)
    documents = [r for r in store.snapshot()["documents"] if r["kind"] == "lesson"]
    return {"status": "blocked", "automated_gate": report.automated_gate,
            "evaluation_id": str(report.id), "dataset_sha256": report.dataset_sha256,
            "introductory_lessons": len(documents),
            "reviewed_lessons": sum(r["review_status"] != "author-draft" for r in documents),
            "official_leaf_inventory_complete": False,
            "pending_gates": ["Complete official leaf-objective inventory and reviewed original content",
                              "Independent technical and fresh-reader review",
                              "Production identity, retention, deployment/rollback and full DR qualification"],
            "qualification": "Functional local capstone rehearsal, not an enterprise or certification release"}
