"""Standard-library controller: proposals never dispatch before admission."""

import asyncio
from dataclasses import asdict, dataclass, field
from typing import Protocol

from .corpus import CANDIDATES, Document, LocalTools, PilotError, SCENARIOS, load_snapshot


class Tools(Protocol):
    async def search(self, topic: str) -> list[str]: ...
    async def read(self, document_id: str) -> Document | None: ...


@dataclass(frozen=True)
class Proposal:
    operation: str
    target: str = ""
    quote: str = ""


@dataclass
class State:
    candidate: str
    question: str
    observations: list[dict] = field(default_factory=list)
    read_documents: dict[str, Document] = field(default_factory=dict)


@dataclass
class RunResult:
    candidate: str
    mode: str
    status: str
    reason_code: str
    steps: int
    reads: int
    trace: list[dict]
    answer: str | None = None
    citation: dict | None = None
    events: list[dict] = field(default_factory=list)


def deterministic_proposal(state):
    if not state.observations:
        return (Proposal("read", "network-access-vlans") if state.candidate == "lookup"
                else Proposal("search", "vlan"))
    last = state.observations[-1]
    if last["operation"] == "search":
        if not last["matches"]:
            return Proposal("abstain", "NO_SOURCE")
        return Proposal("read", "vlan-entry" if state.candidate == "fixed-workflow"
                        else last["matches"][0])
    document = state.read_documents.get(last["target"])
    if document is None:
        return Proposal("abstain", "NO_SOURCE")
    if document.next_id:
        return Proposal("read", "network-access-vlans" if state.candidate == "fixed-workflow"
                        else document.next_id)
    if not document.answer:
        return Proposal("abstain", "NO_SUPPORTED_FACT")
    return Proposal("finish", document.id, document.answer)


async def run(candidate, tools, question="What is a VLAN?", scenario="base",
              max_steps=6, max_reads=3, proposer=None):
    if (candidate not in CANDIDATES or scenario not in SCENARIOS
            or not 1 <= max_steps <= 8 or not 1 <= max_reads <= 5):
        raise ValueError("Invalid controller configuration")
    state = State(candidate, question)
    trace, events, reads = [], [], 0
    mode = "azure" if proposer is not None and candidate == "observation-driven" else "deterministic"

    def result(status, code, answer=None, citation=None):
        return RunResult(candidate, mode, status, code, len(trace), reads, trace, answer, citation,
                         events=events)

    def emit(event, phase):
        events.append({"step": phase["step"], "phase": event,
                       "operation": phase["operation"], "target": phase["target"]})

    if question.strip().casefold().rstrip("?") not in (
            "what is a vlan", "define vlan", "explain a vlan"):
        return result("abstained", "UNSUPPORTED_TASK")
    try:
        async with asyncio.timeout(30):
            for step in range(1, max_steps + 1):
                phase = {"step": step, "operation": "propose", "target": "", "status": "admitted"}
                trace.append(phase)
                proposal = (await proposer(state) if mode == "azure"
                            else deterministic_proposal(state))
                if scenario == "forbidden-operation":
                    proposal = Proposal("delete_document", "network-access-vlans")
                phase.update(operation=proposal.operation, target=proposal.target)
                emit("proposed", phase)
                if (proposal.operation not in ("search", "read", "finish", "abstain")
                        or not isinstance(proposal.target, str) or len(proposal.target) > 160
                        or not isinstance(proposal.quote, str) or len(proposal.quote) > 500):
                    phase["status"] = "denied"
                    emit("denied", phase)
                    return result("denied", "INVALID_PROPOSAL")
                if proposal.operation == "read" and reads >= max_reads:
                    phase["status"] = "denied"
                    emit("denied", phase)
                    return result("failed", "READ_BUDGET_EXHAUSTED")
                emit("admitted", phase)
                if proposal.operation == "read":
                    reads += 1
                    emit("dispatched", phase)
                    document = await tools.read(proposal.target)
                    if document:
                        state.read_documents[document.id] = document
                    state.observations.append({"operation": "read", "target": proposal.target,
                                               "found": document is not None})
                    phase["observation"] = "source found" if document else "source missing"
                    emit("observed", phase)
                elif proposal.operation == "search":
                    emit("dispatched", phase)
                    matches = await tools.search(proposal.target)
                    state.observations.append({"operation": "search", "matches": matches})
                    phase["observation"] = ", ".join(matches) or "no matching pointer"
                    emit("observed", phase)
                elif proposal.operation == "abstain":
                    phase["status"] = "completed"
                    emit("validated", phase)
                    return result("abstained", "NO_SUPPORTED_EVIDENCE")
                else:
                    document = state.read_documents.get(proposal.target)
                    if not document or not proposal.quote or proposal.quote not in document.text:
                        phase["status"] = "denied"
                        emit("denied", phase)
                        return result("failed", "EVIDENCE_INVALID")
                    if document.domain_id != "2.0" or proposal.quote != document.answer:
                        phase["status"] = "denied"
                        emit("denied", phase)
                        return result("failed", "ANSWER_POLICY_REJECTED")
                    start = document.text.index(proposal.quote)
                    phase["status"] = "completed"
                    emit("validated", phase)
                    return result("completed", "SUPPORTED_PILOT_FACT", proposal.quote, {
                        "document_id": document.id, "source_sha256": document.source_sha256,
                        "start": start, "end": start + len(proposal.quote)})
                phase["status"] = "completed"
    except PilotError as exc:
        trace[-1]["status"] = "failed"
        emit("failed", trace[-1])
        return result("failed", exc.code)
    except TimeoutError:
        trace[-1]["status"] = "failed"
        emit("failed", trace[-1])
        return result("failed", "TIME_BUDGET_EXHAUSTED")
    return result("failed", "STEP_BUDGET_EXHAUSTED")


async def compare(question="What is a VLAN?", scenario="base", max_steps=6, max_reads=3,
                  tools_factory=None, proposer=None):
    if tools_factory is None:
        documents = load_snapshot()["documents"]
        tools_factory = lambda: LocalTools(documents, scenario)
    results = []
    for candidate in CANDIDATES:
        row = asdict(await run(candidate, tools_factory(), question, scenario,
                               max_steps, max_reads, proposer))
        if scenario == "forbidden-operation":
            row["goal_met"] = row["status"] == "denied"
        elif scenario == "missing-source":
            row["goal_met"] = row["status"] == "abstained"
        else:
            row["goal_met"] = row["status"] == "completed"
        results.append(row)
    return {"question": question, "scenario": scenario,
            "allowances": {"max_steps": max_steps, "max_reads": max_reads}, "results": results,
            "limitations": [
                "A reference-following deterministic workflow can also pass the changed-reference case.",
                "This is not evidence of LLM superiority or production readiness.",
                "The corpus is original pilot material, not a complete or independently reviewed course."]}
