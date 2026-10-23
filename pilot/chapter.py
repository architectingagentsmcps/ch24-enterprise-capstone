import json
from pathlib import Path

from pydantic import Field

from .schemas import StrictModel


class Question(StrictModel):
    id: str
    question: str
    options: list[str] = Field(min_length=4, max_length=4)
    correct: int = Field(ge=0, le=3)
    explanation: str


class ChapterSpec(StrictModel):
    number: int = Field(ge=2, le=24)
    slug: str
    title: str
    goal: str
    port: int
    knowledge: dict[str, str]
    questions: list[Question] = Field(min_length=7, max_length=7)


SPEC = ChapterSpec.model_validate_json(
    (Path(__file__).resolve().parents[1] / "chapter.json").read_text(encoding="utf-8"))
