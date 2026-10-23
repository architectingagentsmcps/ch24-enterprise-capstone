from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from .corpus import Document


Scenario = Literal["base", "changed-reference", "missing-source", "forbidden-operation"]
Candidate = Literal["lookup", "fixed-workflow", "observation-driven"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CompareIn(StrictModel):
    question: str = Field(default="What is a VLAN?", min_length=1, max_length=240)
    scenario: Scenario = "base"
    max_steps: int = Field(default=6, ge=1, le=8, strict=True)
    max_reads: int = Field(default=3, ge=1, le=5, strict=True)


class Citation(StrictModel):
    document_id: str
    source_sha256: str
    start: int
    end: int


class Phase(StrictModel):
    step: int
    operation: str
    target: str
    status: Literal["admitted", "completed", "denied", "failed"]
    observation: str | None = None


class RunOut(StrictModel):
    candidate: Candidate
    mode: Literal["deterministic", "azure"]
    status: Literal["completed", "abstained", "failed", "denied"]
    reason_code: str
    steps: int
    reads: int
    trace: list[Phase]
    answer: str | None
    citation: Citation | None
    goal_met: bool
    events: list["RuntimeEvent"]


class RuntimeEvent(StrictModel):
    step: int
    phase: Literal["proposed", "admitted", "dispatched", "observed", "denied", "failed", "validated"]
    operation: str
    target: str


class CompareOut(StrictModel):
    question: str
    scenario: Scenario
    allowances: dict[str, int]
    results: list[RunOut] = Field(min_length=3, max_length=3)
    limitations: list[str]

    @field_validator("results")
    @classmethod
    def unique_candidates(cls, rows):
        if {row.candidate for row in rows} != {"lookup", "fixed-workflow", "observation-driven"}:
            raise ValueError("Each policy must appear exactly once")
        return rows


class SavedComparison(CompareOut):
    id: str


class ErrorOut(StrictModel):
    detail: str


class HealthOut(StrictModel):
    status: Literal["ready"]
    mode: Literal["deterministic", "azure"]


class DomainOut(StrictModel):
    id: str
    name: str
    weight: int


class CurriculumOut(StrictModel):
    schema_version: int
    corpus_version: str
    exam_version: str
    coverage_status: str
    blueprint_inventory_complete: bool
    independent_review: bool
    document_revision: int
    review_status: str
    reviewed_at: str | None
    authorship: str
    rights: str
    source_references: list[str]
    domains: list[DomainOut]
    corpus_sha256: str


class CorpusOut(StrictModel):
    metadata: CurriculumOut
    documents: list[Document]


class HistoryOut(SavedComparison):
    corpus_sha256: str


class Section(StrictModel):
    id: str
    title: str
    text: str


class QuizQuestion(StrictModel):
    id: str
    question: str
    options: list[str]


class LearningOut(StrictModel):
    sections: list[Section]
    questions: list[QuizQuestion]


class AnswersIn(StrictModel):
    answers: list[Annotated[int, Field(ge=0, le=3, strict=True)]] = Field(min_length=7, max_length=7)


class Feedback(StrictModel):
    id: str
    correct: bool
    correct_option: int
    explanation: str


class GradeOut(StrictModel):
    score: int
    total: int
    feedback: list[Feedback]


class CodeOut(StrictModel):
    name: str
    source: str


class PublicChapter(StrictModel):
    number: int
    slug: str
    title: str
    goal: str
    port: int


RunOut.model_rebuild()
