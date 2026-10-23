from typing import Literal
from uuid import UUID, uuid4

from pydantic import Field

from .capabilities import LessonID
from .schemas import StrictModel


class JobIn(StrictModel):
    request_id: UUID = Field(default_factory=uuid4)
    document_id: LessonID = "network-access-vlans"
    cidr: str = Field(default="192.0.2.70/26", min_length=3, max_length=43)
    allow_draft_preview: bool = Field(default=False, strict=True)
    max_tasks: int = Field(default=3, ge=0, le=3, strict=True)
    fixture: Literal["base", "reply-lost", "pause"] = "base"


class JobOut(StrictModel):
    status: Literal["pending", "running", "completed", "failed", "denied", "cancelled"]
    reason_code: str
    workflow_id: str | None = None
    run_id: str | None = None
    replayed: bool = False
    trace_id: str | None = None
    results: list[dict] = Field(default_factory=list)
    attempts: list[int] = Field(default_factory=list)
    qualification: str = ("Actual Temporal; three read-only activities, at most three attempts each. "
                          "Attempts list counts only verified completed parts, not unknown failed attempts. "
                          "Local recovery proof, not production disaster-recovery qualification.")


class JobEvents(StrictModel):
    workflow_id: str
    events: list[str]
    pending_attempts: list[int]
