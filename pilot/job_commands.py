import hashlib
import json

from fastapi import HTTPException
from sqlalchemy import Boolean, JSON, Column, MetaData, String, Table, insert, select, update
from sqlalchemy.exc import IntegrityError

metadata = MetaData()
commands = Table("durable_job_commands", metadata,
                 Column("id", String, primary_key=True),
                 Column("fingerprint", String, nullable=False),
                 Column("request", JSON, nullable=False),
                 Column("lost_once", Boolean, nullable=False))


def initialize(store):
    metadata.create_all(store.engine)


def fingerprint(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def read_command(store, identity):
    with store.engine.connect() as connection:
        row = connection.execute(select(commands).where(commands.c.id == str(identity))).mappings().first()
    if row is None:
        raise HTTPException(404, "JOB_COMMAND_NOT_FOUND")
    return row


def record_intent(store, request):
    payload = {**request.model_dump(mode="json"),
               "corpus_sha256": store.snapshot()["metadata"]["corpus_sha256"]}
    digest = fingerprint(payload)
    try:
        with store.engine.begin() as connection:
            connection.execute(insert(commands).values(id=str(request.request_id),
                fingerprint=digest, request=payload, lost_once=False))
    except IntegrityError:
        existing = read_command(store, request.request_id)
        if existing["fingerprint"] != digest:
            raise HTTPException(409, "IDEMPOTENCY_PAYLOAD_CONFLICT")
    return read_command(store, request.request_id)


def lose_ack_once(store, identity):
    with store.engine.begin() as connection:
        changed = connection.execute(update(commands).where(
            commands.c.id == str(identity), commands.c.lost_once.is_(False)).values(lost_once=True))
    return changed.rowcount == 1
