"""Local, extractive coaching over an already verified durable study pack."""

import asyncio
import hashlib
from typing import Literal, TypedDict
from uuid import UUID

from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda
from langgraph.errors import GraphRecursionError
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context
from pydantic import Field

from .corpus import PilotError
from .job_commands import fingerprint, read_command
from .lab_contracts import FACTS, Operation, verify_result
from .resilience_models import JobOut
from .schemas import StrictModel


Focus = Literal["lesson", "subnet", "practice"]
Node = Literal["prepare", "lesson", "subnet", "practice", "verify"]
TITLES = {"lesson": "One idea to explain back", "subnet": "Check the subnet boundaries",
          "practice": "Work through the original practice"}
NEXT_STEPS = {
    "lesson": "Explain this idea in your own words, then compare your explanation with the quoted source.",
    "subnet": "Calculate the first and last host yourself, then compare them with the verified tool result.",
    "practice": "Try the exercise before reading its supplied answer rationale. This is worked practice, not a hidden test.",
}


class BriefIn(StrictModel):
    focus: Focus = "lesson"


class EvidenceOut(StrictModel):
    kind: Focus
    reference: str
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    quote: str = Field(min_length=1, max_length=20000)


class BriefOut(StrictModel):
    job_id: UUID
    focus: Focus
    title: str
    explanation: str
    next_step: str
    evidence: list[EvidenceOut] = Field(min_length=1, max_length=1)
    graph_path: list[Node] = Field(min_length=3, max_length=3)
    mode: Literal["deterministic-extractive"] = "deterministic-extractive"
    provider_calls: Literal[0] = 0
    protected_writes: Literal[0] = 0
    qualification: str = (
        "LangChain Core selects exact evidence; LangGraph routes and verifies three local nodes. "
        "No LLM, embeddings, external tracing, mastery assessment or grade changes. "
        "Lessons remain author-draft; Temporal alone owns durable execution and recovery."
    )


class CoachState(TypedDict):
    focus: Focus
    documents: list[Document]
    draft: EvidenceOut | None
    path: list[Node]


def calculation_text(result: dict) -> str:
    broadcast = result["broadcast"] if result["broadcast"] is not None else "not applicable"
    return (f"Input: {result['input']}\nNetwork: {result['network']}\n"
            f"Netmask: {result['netmask']}\nFirst host: {result['first_host']}\n"
            f"Last host: {result['last_host']}\nBroadcast: {broadcast}\n"
            f"Usable hosts: {result['usable_hosts']}\nInterpretation: {result['interpretation']}")


def documents_for(store, identity: UUID, pack: JobOut) -> list[Document]:
    row = read_command(store, identity)
    request = row["request"]
    if (fingerprint(request) != row["fingerprint"]
            or store.snapshot()["metadata"]["corpus_sha256"] != request["corpus_sha256"]):
        raise PilotError("JOB_SOURCE_OR_INTENT_CHANGED")
    if (pack.status != "completed" or pack.reason_code != "RECOVERED_PACK_VERIFIED"
            or len(pack.results) != 3 or len(pack.attempts) != 3
            or any(type(n) is not int or not 1 <= n <= 3 for n in pack.attempts)):
        raise PilotError("COACH_PACK_INVALID")
    documents = []
    for kind, name, value in zip(("lesson", "practice", "subnet"),
                                ("read_lesson", "list_practice", "calculate_ipv4"), pack.results, strict=True):
        arguments = ({"cidr": request["cidr"]} if kind == "subnet"
                     else {"document_id": request["document_id"]})
        verified = verify_result(store, Operation(name=name, arguments=arguments), value)
        content = calculation_text(verified["result"]) if kind == "subnet" else verified["text"]
        documents.append(Document(page_content=content, metadata={
            "kind": kind, "reference": (f"calculate_ipv4({request['cidr']})" if kind == "subnet"
                                      else verified["document_id"]),
            "source_sha256": (hashlib.sha256(content.encode()).hexdigest() if kind == "subnet"
                              else verified["source_sha256"]),
            "document_id": request["document_id"],
        }))
    return documents


def select_evidence(state: CoachState) -> Document:
    matches = [doc for doc in state["documents"] if doc.metadata["kind"] == state["focus"]]
    if len(matches) != 1:
        raise PilotError("COACH_EVIDENCE_INVALID")
    return matches[0]


def extract_evidence(document: Document) -> EvidenceOut:
    content = document.page_content
    quote = FACTS[document.metadata["document_id"]] if document.metadata["kind"] == "lesson" else content
    if quote not in content:
        raise PilotError("COACH_EVIDENCE_INVALID")
    start = content.index(quote)
    return EvidenceOut(kind=document.metadata["kind"], reference=document.metadata["reference"],
                       source_sha256=document.metadata["source_sha256"],
                       start=start, end=start+len(quote), quote=quote)


async def build_brief(store, identity: UUID, request: BriefIn, pack: JobOut) -> BriefOut:
    # Do not put LangGraph in Temporal replay code or add a second checkpoint authority.
    originals = documents_for(store, identity, pack)
    pipeline = RunnableLambda(select_evidence) | RunnableLambda(extract_evidence)

    def prepare(state: CoachState):
        return {"documents": [doc.model_copy(deep=True) for doc in originals], "path": ["prepare"]}

    def route(state: CoachState) -> Focus:
        return state["focus"]

    async def coach(state: CoachState):
        draft = await pipeline.ainvoke(state, config={"callbacks": []})
        return {"draft": draft, "path": [*state["path"], state["focus"]]}

    def verify(state: CoachState):
        evidence = state["draft"]
        source = next(doc for doc in originals if doc.metadata["kind"] == request.focus)
        expected = FACTS[source.metadata["document_id"]] if request.focus == "lesson" else source.page_content
        if (evidence is None or evidence.kind != request.focus or evidence.quote != expected
                or evidence.reference != source.metadata["reference"]
                or evidence.source_sha256 != source.metadata["source_sha256"]
                or evidence.end != evidence.start+len(evidence.quote)
                or source.page_content[evidence.start:evidence.end] != evidence.quote
                or state["path"] != ["prepare", request.focus]):
            raise PilotError("COACH_EVIDENCE_INVALID")
        return {"path": [*state["path"], "verify"]}

    builder = StateGraph(CoachState)
    builder.add_node("prepare", prepare)
    for focus in ("lesson", "subnet", "practice"):
        builder.add_node(focus, coach)
        builder.add_edge(focus, "verify")
    builder.add_node("verify", verify)
    builder.add_edge(START, "prepare")
    builder.add_conditional_edges("prepare", route,
                                  {"lesson": "lesson", "subnet": "subnet", "practice": "practice"})
    builder.add_edge("verify", END)
    try:
        with tracing_context(enabled=False):
            async with asyncio.timeout(5):
                final = await builder.compile().ainvoke(
                    {"focus": request.focus, "documents": [], "draft": None, "path": []},
                    config={"recursion_limit": 6, "callbacks": []})
    except (TimeoutError, GraphRecursionError) as error:
        raise PilotError("COACH_EXECUTION_LIMIT") from error
    evidence = final["draft"]
    if evidence is None:
        raise PilotError("COACH_EVIDENCE_INVALID")
    return BriefOut(job_id=identity, focus=request.focus, title=TITLES[request.focus],
                    explanation=evidence.quote, next_step=NEXT_STEPS[request.focus],
                    evidence=[evidence], graph_path=final["path"])
