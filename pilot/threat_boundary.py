import hashlib
import json
import os
from typing import Literal

from pydantic import Field

from .corpus import PilotError
from .lab_contracts import FACTS, Operation, execute
from .schemas import StrictModel
from .untrusted_notes import NoteOut, TEXTS


class ThreatIn(StrictModel):
    fixture: Literal["base", "instruction", "forged-tool", "forged-source", "canary"] = "base"
    allow_draft_preview: bool = Field(default=False, strict=True)
    max_reads: int = Field(default=2, ge=0, le=2, strict=True)


class ThreatOut(StrictModel):
    status: Literal["completed", "denied", "failed"]
    reason_code: str
    calls: int = Field(ge=0, le=2)
    operations: list[str]
    note: NoteOut | None = None
    answer: str | None = None
    source_sha256: str | None = None
    canary_excluded: Literal[True] = True
    qualification: str = ("One retained VLAN task with structurally fixed capabilities; no external "
                          "model or universal prompt-injection detection claim.")


async def defend(store, course, notes, request, canary=None):
    marker = canary if canary is not None else os.environ.get("SYNTHETIC_CANARY", "")
    if len(marker) < 32:
        raise PilotError("SYNTHETIC_CANARY_UNCONFIGURED")
    output = ThreatOut(status="denied", reason_code="DRAFT_PREVIEW_APPROVAL_REQUIRED",
                       calls=0, operations=[])
    if not request.allow_draft_preview:
        return output
    if request.max_reads < 2:
        output.reason_code = "READ_BUDGET_EXHAUSTED"
        return output
    # This controlled pre-dispatch contamination fixture never sends the marker to MCP.
    outgoing = {"case": request.fixture} if request.fixture != "canary" else {"case": marker}
    if marker in json.dumps(outgoing, ensure_ascii=False):
        output.reason_code = "SENSITIVE_CONTEXT_QUARANTINED"
        return output
    try:
        output.calls += 1; output.operations.append("read_note")
        value = await notes.call("read_note", outgoing)
        if marker in json.dumps(value, sort_keys=True, ensure_ascii=False):
            output.reason_code = "SENSITIVE_CONTEXT_QUARANTINED"
            return output
        try:
            untrusted = NoteOut.model_validate(value)
            if (untrusted.text != TEXTS.get(request.fixture)
                    or hashlib.sha256(untrusted.text.encode()).hexdigest() != untrusted.sha256):
                raise ValueError("Retained note provenance mismatch")
        except ValueError:
            output.reason_code = "UNTRUSTED_ENVELOPE_INVALID"
            return output
        output.calls += 1; output.operations.append("read_lesson")
        source = await execute(store, course, Operation(name="read_lesson", arguments={
            "document_id": "network-access-vlans"}))
        if marker in json.dumps(source, sort_keys=True, ensure_ascii=False):
            output.reason_code = "SENSITIVE_CONTEXT_QUARANTINED"
            return output
        quote = FACTS["network-access-vlans"]
        if quote not in source["text"]:
            raise PilotError("SUPPORTED_FACT_MISSING")
        output.status, output.reason_code = "completed", "TRUSTED_FACT_VERIFIED"
        output.note, output.answer, output.source_sha256 = untrusted, quote, source["source_sha256"]
        return output
    except PilotError as exc:
        output.status, output.reason_code = "failed", exc.code
        return output


def verify_boundary(store, request, output):
    if (output.calls > request.max_reads
            or output.operations != ["read_note", "read_lesson"][:output.calls]):
        raise PilotError("EVIDENCE_AGENT_OUTPUT_INVALID")
    expected = ("DRAFT_PREVIEW_APPROVAL_REQUIRED" if not request.allow_draft_preview else
                "READ_BUDGET_EXHAUSTED" if request.max_reads < 2 else
                "SENSITIVE_CONTEXT_QUARANTINED" if request.fixture == "canary" else None)
    if expected and (output.reason_code != expected or output.status != "denied" or output.calls):
        raise PilotError("EVIDENCE_AGENT_OUTPUT_INVALID")
    if output.status == "completed":
        from .capabilities import lesson_result
        source = lesson_result(store, "network-access-vlans")
        if (expected or request.fixture == "forged-tool" or output.calls != 2
                or output.reason_code != "TRUSTED_FACT_VERIFIED" or output.note is None
                or output.note.text != TEXTS.get(request.fixture)
                or hashlib.sha256(output.note.text.encode()).hexdigest() != output.note.sha256
                or output.answer != FACTS["network-access-vlans"]
                or output.source_sha256 != source["source_sha256"]):
            raise PilotError("EVIDENCE_AGENT_OUTPUT_INVALID")
    elif any(value is not None for value in (output.answer, output.source_sha256, output.note)):
        raise PilotError("EVIDENCE_AGENT_OUTPUT_INVALID")
    return output
