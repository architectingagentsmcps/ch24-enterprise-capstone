"""Small W3C-correlated SQL span store; never records headers, prompts or arbitrary attributes."""

from contextlib import contextmanager
from contextvars import ContextVar
import re
import secrets
import sys
from time import perf_counter, time

from sqlalchemy import Column, Float, Integer, MetaData, String, Table, insert, select, delete

context = ContextVar("trace_context", default=None)
metadata = MetaData()
spans = Table("operation_spans", metadata, Column("id", String, primary_key=True),
              Column("trace_id", String, nullable=False), Column("parent_id", String),
              Column("component", String, nullable=False), Column("operation", String, nullable=False),
              Column("status", String, nullable=False), Column("elapsed_ms", Float, nullable=False),
              Column("attempt", Integer, nullable=False), Column("recorded_at", Float, nullable=False))


def initialize(store):
    metadata.create_all(store.engine)


def parse_parent(value):
    match = re.fullmatch(r"00-([0-9a-f]{32})-([0-9a-f]{16})-01", value)
    if match and int(match[1], 16) and int(match[2], 16):
        return match[1], match[2]
    return None


@contextmanager
def span(store, trace_id, component, operation, parent_id=None, attempt=1):
    if not re.fullmatch(r"[0-9a-f]{32}", trace_id) or not int(trace_id, 16):
        raise ValueError("Invalid server trace ID")
    identity, start = secrets.token_hex(8), perf_counter()
    previous = context.get()
    parent_id = parent_id or (previous[1] if previous and previous[0] == trace_id else None)
    token = context.set((trace_id, identity))
    try:
        yield identity
    finally:
        status = "failed" if sys.exc_info()[0] else "completed"
        context.reset(token)
        with store.engine.begin() as connection:
            connection.execute(insert(spans).values(
                id=identity, trace_id=trace_id, parent_id=parent_id, component=component,
                operation=operation, status=status, elapsed_ms=(perf_counter()-start)*1000,
                attempt=attempt, recorded_at=time()))


def read_trace(store, identity):
    with store.engine.connect() as connection:
        return [dict(row) for row in connection.execute(select(spans).where(
            spans.c.trace_id == identity).order_by(spans.c.recorded_at).limit(200)).mappings()]


def purge(store, before):
    with store.engine.begin() as connection:
        return connection.execute(delete(spans).where(spans.c.recorded_at < before)).rowcount
