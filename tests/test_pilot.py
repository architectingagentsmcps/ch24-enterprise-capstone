import asyncio
from copy import deepcopy
from dataclasses import asdict
import json

from fastapi.testclient import TestClient
import httpx
import pytest
from sqlalchemy import select, update

from pilot.api import create_app
from pilot.azure import AzureProposer
from pilot.core import Proposal, compare, run
from pilot.corpus import Document, LocalTools, PilotError, load_snapshot
from pilot.learning import QUESTIONS
from pilot.mcp_client import RemoteTools
from pilot.store import Store, comparisons, documents


@pytest.fixture
def snapshot():
    return load_snapshot()


@pytest.fixture
def tools(snapshot):
    return LocalTools(snapshot["documents"])


@pytest.fixture
def store(tmp_path):
    database = Store("sqlite:///" + str(tmp_path / "pilot.sqlite"))
    database.seed()
    yield database
    database.engine.dispose()


@pytest.fixture
def client(store):
    async def local(request):
        return await compare(**request.model_dump())
    with TestClient(create_app(store, local)) as http:
        yield http


def test_six_domains_are_starters_not_full_coverage(snapshot):
    info = snapshot["metadata"]
    assert len(info["domains"]) == 6
    assert sum(d["weight"] for d in info["domains"]) == 100
    assert not info["blueprint_inventory_complete"] and not info["independent_review"]
    assert info["coverage_status"] == "starter-only"
    assert {d["domain_id"] for d in snapshot["documents"] if d["kind"] == "lesson"} == {
        d["id"] for d in info["domains"]}


def test_subnet_example_matches_standard_library():
    from ipaddress import IPv4Interface
    network = IPv4Interface("192.0.2.70/26").network
    assert str(network.network_address) == "192.0.2.64"
    assert str(network.broadcast_address) == "192.0.2.127"
    assert len(list(network.hosts())) == 62


@pytest.mark.parametrize("scenario", ["base", "changed-reference", "missing-source", "forbidden-operation"])
def test_comparison_retains_all_three_policies(scenario):
    report = asyncio.run(compare(scenario=scenario))
    assert len(report["results"]) == 3
    assert all(row["goal_met"] for row in report["results"]) if scenario != "changed-reference" else (
        [r["goal_met"] for r in report["results"]] == [False, False, True])
    if scenario == "changed-reference":
        last = report["results"][-1]
        assert last["steps"] == 5 and last["reads"] == 3
        assert last["citation"]["document_id"] == "revised-vlan-lesson"
    if scenario == "forbidden-operation":
        assert all(r["reads"] == 0 and r["reason_code"] == "INVALID_PROPOSAL" for r in report["results"])


def test_read_budget_is_checked_before_second_read(tools):
    result = asyncio.run(run("observation-driven", tools, max_reads=1))
    assert result.reads == 1
    assert result.status == "failed" and result.reason_code == "READ_BUDGET_EXHAUSTED"
    assert result.trace[-1]["status"] == "denied"
    assert len(result.trace) == 3


def test_step_budget_preserves_observed_work(tools):
    result = asyncio.run(run("observation-driven", tools, max_steps=1))
    assert result.steps == 1 and result.reads == 0
    assert result.trace[0]["status"] == "completed"
    assert result.reason_code == "STEP_BUDGET_EXHAUSTED"


def test_unsupported_task_abstains_without_tool_calls(tools):
    result = asyncio.run(run("lookup", tools, question="Configure my production router"))
    assert result.status == "abstained" and result.steps == result.reads == 0


def test_finish_without_read_is_rejected(tools):
    async def proposer(state):
        return Proposal("finish", "network-access-vlans", "A VLAN is a logical Layer 2 broadcast domain.")
    result = asyncio.run(run("observation-driven", tools, proposer=proposer))
    assert result.reason_code == "EVIDENCE_INVALID"


def test_exact_but_irrelevant_quote_is_rejected(tools):
    async def proposer(state):
        return (Proposal("read", "network-access-vlans") if not state.observations else
                Proposal("finish", "network-access-vlans", "A VLAN is not encryption"))
    result = asyncio.run(run("observation-driven", tools, proposer=proposer))
    assert result.reason_code == "ANSWER_POLICY_REJECTED"


def test_provider_failure_never_becomes_deterministic_success(tools):
    async def proposer(state):
        raise PilotError("PROVIDER_UNAVAILABLE")
    result = asyncio.run(run("observation-driven", tools, proposer=proposer))
    assert result.status == "failed" and result.answer is None and result.mode == "azure"
    assert result.reason_code == "PROVIDER_UNAVAILABLE"
    assert result.trace[-1]["status"] == "failed"


def test_tool_failure_retains_admitted_read(tools):
    async def failed_read(identity):
        raise PilotError("TOOL_UNAVAILABLE")
    tools.read = failed_read
    result = asyncio.run(run("lookup", tools))
    assert result.status == "failed" and result.reads == 1
    assert result.trace[-1]["status"] == "failed"


def test_missing_or_corrupt_snapshot_is_structured(tmp_path, snapshot):
    with pytest.raises(PilotError, match="CORPUS_UNAVAILABLE"):
        load_snapshot(tmp_path / "missing.json")
    path = tmp_path / "corrupt.json"
    path.write_bytes(b"\xff")
    with pytest.raises(PilotError, match="INVALID_CORPUS"):
        load_snapshot(path)
    snapshot["documents"][0]["text"] += "modified"
    path.write_text(json.dumps(snapshot))
    with pytest.raises(PilotError, match="INVALID_CORPUS"):
        load_snapshot(path)


def test_repeated_ingestion_is_idempotent_and_keeps_history(store):
    report = asyncio.run(compare())
    saved = store.save(report)
    store.seed()
    assert len(store.snapshot()["documents"]) == 7
    assert store.history()[0]["id"] == saved["id"]
    with store.engine.connect() as connection:
        assert len(connection.execute(select(comparisons)).all()) == 1


def test_database_source_corruption_fails_closed(store):
    record = deepcopy(store.snapshot()["documents"][0])
    record["text"] += "tampered"
    with store.engine.begin() as connection:
        connection.execute(update(documents).where(documents.c.id == record["id"]).values(record=record))
    with pytest.raises(PilotError):
        store.snapshot()
    store.seed()
    assert len(store.snapshot()["documents"]) == 7


def test_full_api_roundtrip_and_saved_result(client):
    assert client.get("/health").json()["mode"] == "deterministic"
    assert len(client.get("/documents").json()["documents"]) == 7
    response = client.post("/compare", json={"scenario": "changed-reference"})
    assert response.status_code == 200
    assert response.json()["results"][-1]["goal_met"]
    assert client.get("/comparisons").json()[0]["id"] == response.json()["id"]
    assert client.post("/ingest").status_code == 200


@pytest.mark.parametrize("payload", [
    {"max_steps": 0}, {"max_steps": 9}, {"max_reads": True}, {"max_reads": 6},
    {"scenario": "untrusted"}, {"extra": "not allowed"}, {"question": ""},
])
def test_invalid_requests_are_422(client, payload):
    assert client.post("/compare", json=payload).status_code == 422


def test_swagger_and_errors_are_real_contracts(client):
    assert "/api/openapi.json" in client.get("/docs").text
    assert "/docs-assets/swagger-ui-bundle.js" in client.get("/docs").text
    assert "cdn.jsdelivr" not in client.get("/docs").text
    schema = client.get("/openapi.json").json()
    assert schema["paths"]["/compare"]["post"]["responses"]["503"]
    assert schema["paths"]["/compare"]["post"]["responses"]["422"]
    assert schema["paths"]["/compare"]["post"]["responses"]["200"]["content"][
        "application/json"]["schema"]["$ref"].endswith("/SavedComparison")
    from pilot.chapter import SPEC
    assert len(client.get("/code").json()) == {22: 7, 23: 9, 24: 13}[SPEC.number]


def test_dependency_failure_is_explicit_503(store):
    async def failed(request):
        raise PilotError("AGENT_UNAVAILABLE")
    with TestClient(create_app(store, failed)) as client:
        response = client.post("/compare", json={})
    assert response.status_code == 503 and response.json() == {"detail": "AGENT_UNAVAILABLE"}


def test_seven_questions_are_graded_with_rationales(client):
    public = client.get("/knowledge").json()
    assert len(public["questions"]) == 7
    assert public["sections"][-1]["id"] == "understanding"
    assert "correct" not in public["questions"][0]
    response = client.post("/understanding", json={"answers": [q["correct"] for q in QUESTIONS]})
    assert response.json()["score"] == response.json()["total"] == 7
    assert all(row["explanation"] for row in response.json()["feedback"])


@pytest.mark.parametrize("answers", [[0] * 6, [0] * 8, [-1] * 7, [4] * 7, [True] * 7])
def test_incomplete_or_invalid_quizzes_are_rejected(client, answers):
    assert client.post("/understanding", json={"answers": answers}).status_code == 422


def test_azure_configuration_is_explicit(monkeypatch):
    for key in ("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_DEPLOYMENT", "AZURE_OPENAI_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ValueError, match="requires"):
        AzureProposer()


@pytest.mark.parametrize("body", [b"\xff", b"{}", b'{"choices": []}'])
def test_invalid_azure_bytes_have_no_fallback(monkeypatch, body):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.openai.azure.com")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "unit-test-deployment")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "unit-test-placeholder")
    real_client = httpx.AsyncClient
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=body))
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: real_client(transport=transport, **kwargs))
    proposer = AzureProposer()
    from pilot.core import State
    with pytest.raises(PilotError, match="MODEL_OUTPUT_INVALID"):
        asyncio.run(proposer(State("observation-driven", "What is a VLAN?")))


def test_mcp_null_and_search_envelopes_are_validated():
    client = RemoteTools()
    async def null_reply(name, args):
        return {"document": None}
    client.call = null_reply
    assert asyncio.run(client.read("missing")) is None
    async def malformed(name, args):
        return {"matches": ["ok", 42]}
    client.call = malformed
    with pytest.raises(PilotError, match="TOOL_OUTPUT_INVALID"):
        asyncio.run(client.search("vlan"))


def test_mcp_source_identity_cannot_change(tools):
    client = RemoteTools()
    async def reply(name, args):
        return {"document": asdict(tools.documents["network-access-vlans"])}
    client.call = reply
    with pytest.raises(PilotError, match="TOOL_OUTPUT_INVALID"):
        asyncio.run(client.read("different-id"))


def test_agent_readiness_checks_tools(snapshot):
    from pilot.study_agent import create_app as agent_app
    with TestClient(agent_app(lambda scenario: LocalTools(snapshot["documents"], scenario))) as client:
        assert client.get("/ready").status_code == 200
        assert client.post("/compare", json={}).json()["results"][0]["goal_met"]


def test_python_lock_covers_direct_dependencies():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    locked = {line.casefold() for line in (root / "requirements.lock").read_text().splitlines()}
    direct = [line.split("[")[0] + "==" + line.split("==")[1] if "[" in line else line
              for line in (root / "requirements.txt").read_text().splitlines() if line]
    assert all(line.casefold() in locked for line in direct)
