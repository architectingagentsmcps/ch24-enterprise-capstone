"""Bounded, read-only capabilities shared by discovery and native MCP."""

from typing import Literal

from pydantic import Field
from sqlalchemy import func, select

from .corpus import PilotError
from .schemas import Scenario, StrictModel
from .store import comparisons, default_store
from .telemetry import context, span


LessonID = Literal["ipv4-subnetting", "network-access-vlans", "routing-decisions",
                   "dhcp-and-dns", "access-control-lists", "rest-and-json"]


class LessonIn(StrictModel):
    document_id: LessonID = "network-access-vlans"


class Empty(StrictModel):
    pass


class LessonOut(StrictModel):
    document_id: LessonID
    title: str
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    review_status: Literal["author-draft"]
    text: str = Field(min_length=1, max_length=20000)


class ProgressOut(StrictModel):
    retained_comparisons: int = Field(strict=True, ge=0)
    learner_mastery: None
    qualification: Literal["Saved local experiments, not practice grades or learner mastery"]


def lesson(store, document_id):
    trace = context.get()
    if trace:
        with span(store, trace[0], "retrieval", "source.lookup"):
            return _lesson(store, document_id)
    return _lesson(store, document_id)


def _lesson(store, document_id):
    for row in store.snapshot()["documents"]:
        if row["id"] == document_id and row["kind"] == "lesson":
            return row
    raise PilotError("LESSON_UNAVAILABLE")


def lesson_result(store, document_id, practice=False):
    row = lesson(store, document_id)
    text = row["text"]
    if practice:
        if "## Practise\n" not in text or "## Reference" not in text:
            raise PilotError("PRACTICE_SOURCE_INVALID")
        text = text.split("## Practise\n", 1)[1].split("## Reference", 1)[0].strip()
    return LessonOut(document_id=row["id"], title=row["title"],
                     source_sha256=row["source_sha256"], review_status=row["review_status"],
                     text=text).model_dump()


def progress_result(store):
    store.snapshot()
    with store.engine.connect() as connection:
        count = connection.execute(select(func.count()).select_from(comparisons)).scalar_one()
    return ProgressOut(retained_comparisons=count, learner_mastery=None,
                       qualification="Saved local experiments, not practice grades or learner mastery"
                       ).model_dump()


async def read_lesson(document_id: LessonID, scenario: Scenario = "base") -> dict:
    """Read one bundled original draft lesson; no arbitrary path or URL is accepted."""
    return lesson_result(default_store(), document_id)


async def list_practice(document_id: LessonID, scenario: Scenario = "base") -> dict:
    """Read original worked practice including its answer rationales, not a hidden exam bank."""
    return lesson_result(default_store(), document_id, practice=True)


async def read_progress(scenario: Scenario = "base") -> dict:
    """Count actual saved local experiments, without claiming learner mastery."""
    return progress_result(default_store())
