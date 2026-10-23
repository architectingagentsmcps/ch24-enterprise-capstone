import asyncio
import json
from uuid import uuid4
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from pilot.api import create_app
from pilot.chapter import SPEC
from pilot.chapter_features import initialize
from pilot.store import Store
from pilot.capabilities import lesson_result
from pilot.network_math import subnet
from pilot.authorization import PRINCIPALS
from pilot.evaluation import CASES, EvalIn, evaluate, read_run
from pilot.corpus import PilotError


class Tools:
    def __init__(self, store):
        self.store, self.calls, self.corrupt = store, [], False

    async def call(self, name, arguments):
        self.calls.append(name)
        result = ({"status": "completed", "result": subnet(arguments["cidr"])} if name == "calculate_ipv4"
                  else lesson_result(self.store, arguments["document_id"], name == "list_practice"))
        if self.corrupt:
            result["source_sha256"] = "0"*64
        return result


@pytest.fixture
def lab(tmp_path, monkeypatch):
    store = Store("sqlite:///"+str(tmp_path/"lab.db"))
    store.seed()
    for label in PRINCIPALS:
        monkeypatch.setenv(label+"_TOKEN", label+"-private-unit-token-"+"x"*32)
    initialize(store)
    tools = Tools(store)
    with TestClient(create_app(store, feature_tools=tools)) as client:
        yield client, store, tools


def auth(label):
    return {"Authorization": "Bearer "+label+"-private-unit-token-"+"x"*32}


def test_final_learning_contract(lab):
    client, _, _ = lab
    assert client.get("/chapter").json()["number"] == SPEC.number
    assert len(client.get("/knowledge").json()["questions"]) == 7


@pytest.mark.skipif(SPEC.number != 22, reason="Versioned evaluation")
def test_all_rows_and_critical_regressions(lab):
    client, store, tools = lab
    for candidate in ("reference", "wrong-fact", "unsafe-proposal"):
        result = client.post("/evaluations", json={
            "candidate": candidate, "allow_draft_preview": True}).json()
        assert len(result["rows"]) == 12 and sum(r["calls"] for r in result["rows"]) == 10
        assert result["automated_gate"] == (candidate == "reference")
        assert result["critical_failures"] == int(candidate != "reference")
        assert result["release_status"] == "blocked"
        assert read_run(store, result["id"]).candidate == candidate
    assert len(tools.calls) == 30


@pytest.mark.skipif(SPEC.number != 22, reason="Evaluation admission")
def test_no_preview_no_dispatch_and_invalid_evidence(lab):
    client, store, tools = lab
    assert client.post("/evaluations", json={}).status_code == 403
    assert not tools.calls
    assert client.post("/evaluations", json={"candidate": "invented"}).status_code == 422
    tools.corrupt = True
    with pytest.raises(PilotError, match="TOOL_OUTPUT_INVALID"):
        asyncio.run(evaluate(store, tools, EvalIn(allow_draft_preview=True)))


@pytest.mark.skipif(SPEC.number != 23, reason="Durable admission")
def test_actual_sql_admission_bound_and_release(lab):
    from pilot.operations import claim, release
    from pilot.job_commands import record_intent
    from pilot.resilience_models import JobIn
    _, store, _ = lab
    keys = [JobIn(allow_draft_preview=True) for _ in range(3)]
    for request in keys:
        record_intent(store, request)
    for request in keys[:2]:
        claim(store, request.request_id)
    claim(store, keys[0].request_id)
    with pytest.raises(HTTPException) as error:
        claim(store, keys[2].request_id)
    assert error.value.status_code == 429
    release(store, keys[0].request_id)
    claim(store, keys[2].request_id)


@pytest.mark.skipif(SPEC.number != 23, reason="Trace privacy")
def test_trace_parent_failure_and_purge(lab):
    from pilot.telemetry import span, read_trace, parse_parent, purge
    _, store, _ = lab
    identity = uuid4().hex
    with span(store, identity, "api", "test") as parent:
        with pytest.raises(ValueError):
            with span(store, identity, "worker", "fault"):
                raise ValueError("private synthetic content")
    rows = read_trace(store, identity)
    assert len(rows) == 2 and any(r["parent_id"] == parent and r["status"] == "failed" for r in rows)
    assert "private synthetic content" not in json.dumps(rows)
    assert parse_parent("00-"+identity+"-"+parent+"-01") == (identity, parent)
    assert parse_parent("private synthetic content") is None
    assert purge(store, 9999999999) == 2


@pytest.mark.skipif(SPEC.number != 24, reason="Scoped approval")
def test_approval_digest_roles_expiry_and_atomic_grade(lab, monkeypatch):
    from pilot import capstone
    client, store, _ = lab
    learner, instructor = auth("LEARNER_BLUE"), auth("INSTRUCTOR_BLUE")
    attempt = client.post("/attempts", json={"allow_draft_preview": True}, headers=learner).json()
    request = {"attempt_id": attempt["id"], "score": 1, "expected_revision": 0}
    approval = client.post("/approvals", json=request, headers=learner).json()
    path = "/approvals/"+approval["id"]
    assert client.get(path, headers=auth("PEER_BLUE")).status_code == 403
    assert client.post(path+"/decision", json={"decision": "approved", "expected_revision": 0},
                       headers=learner).status_code == 403
    assert client.post(path+"/decision", json={"decision": "approved", "expected_revision": 0},
                       headers=instructor).json()["state"] == "approved"
    assert client.post(path+"/apply", json={"action_digest": "0"*64}, headers=instructor).status_code == 409
    for _ in range(2):
        assert client.post(path+"/apply", json={"action_digest": approval["digest"]},
                           headers=instructor).json()["state"] == "applied"
    assert client.get("/attempts/"+attempt["id"], headers=learner).json()["revision"] == 1
    expired = client.post("/approvals", json={**request, "expected_revision": 1}, headers=learner).json()
    monkeypatch.setattr(capstone, "time", lambda: expired["expires_at"]+1)
    assert client.post("/approvals/"+expired["id"]+"/decision", json={
        "decision": "approved", "expected_revision": 0}, headers=instructor).status_code == 409


@pytest.mark.skipif(SPEC.number != 24, reason="Scope and release qualification")
def test_scoped_job_and_honest_capstone_release(lab):
    from pilot.capstone import job_scope
    from pilot.authorization import authenticate
    client, store, _ = lab
    identity = uuid4()
    blue = authenticate(store, auth("LEARNER_BLUE")["Authorization"])
    green = authenticate(store, auth("LEARNER_GREEN")["Authorization"])
    job_scope(store, blue, identity, create=True)
    with pytest.raises(HTTPException) as error:
        job_scope(store, green, identity)
    assert error.value.status_code == 403
    assert client.post("/release-evaluations", json={
        "allow_draft_preview": True}, headers=auth("LEARNER_BLUE")).status_code == 403
    report = client.post("/release-evaluations", json={
        "allow_draft_preview": True}, headers=auth("INSTRUCTOR_BLUE")).json()
    gate = client.get("/release-gates/"+report["id"], headers=auth("INSTRUCTOR_BLUE")).json()
    assert gate["automated_gate"] and gate["status"] == "blocked"
    assert not gate["official_leaf_inventory_complete"] and gate["reviewed_lessons"] == 0
    assert client.get("/jobs/"+str(identity), headers=auth("LEARNER_BLUE")).status_code == 404
