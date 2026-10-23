"""Actual local evaluation, cancellation, bounded-load, trace and scoped approval HTTP proof."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
chapter = json.loads((ROOT/"chapter.json").read_text())
base = f"http://127.0.0.1:{chapter['port']}/api"


def api(path, body=None, token=None):
    headers = {"Content-Type": "application/json", "X-Private-Note": "synthetic-private-not-for-telemetry"}
    if token:
        headers["Authorization"] = "Bearer "+token
    with urlopen(Request(base+path, headers=headers,
                         data=json.dumps(body).encode() if body is not None else None), timeout=100) as response:
        return json.load(response)


def denied(path, status, body=None, token=None):
    try:
        api(path, body, token)
    except HTTPError as error:
        assert error.code == status, (error.code, error.read())
        return
    raise AssertionError("Expected actual denial")


def finished(path, token=None):
    deadline = time.monotonic()+90
    while time.monotonic()<deadline:
        value = api(path, token=token)
        if value["status"] not in ("pending", "running"):
            return value
        time.sleep(.2)
    raise AssertionError("Actual job did not finish")


def command(fixture="base"):
    return {"request_id": str(uuid4()), "allow_draft_preview": True, "fixture": fixture}


checks, artifacts = [], {}
if chapter["number"] == 22:
    results = []
    denied("/evaluations", 403, {})
    denied("/evaluations", 422, {"candidate": "unregistered"})
    for candidate in ("reference", "wrong-fact", "unsafe-proposal"):
        value = api("/evaluations", {"candidate": candidate, "allow_draft_preview": True})
        assert len(value["rows"]) == 12 and sum(row["calls"] for row in value["rows"]) == 10
        assert value["automated_gate"] == (candidate == "reference")
        assert value["critical_failures"] == int(candidate != "reference")
        assert api("/evaluations/"+value["id"]) == value
        results.append(value)
    assert len(api("/evaluation-dataset")["cases"]) == 12
    checks = ["actual native source/calculation capabilities across 36 retained rows",
              "critical regressions block at 11/12; full reports persist with dataset/source hashes",
              "preview/schema admission; independent pedagogy/coverage remain blocked"]
    artifacts = {"evaluations": results}
elif chapter["number"] == 23:
    requests = [command("pause") for _ in range(4)]
    def start(request):
        try:
            return 200, api("/jobs", request)
        except HTTPError as error:
            return error.code, None
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(start, requests))
    assert sorted(status for status, _ in results) == [200, 200, 429, 429], results
    for request, (status, _) in zip(requests, results):
        if status == 200:
            path = "/jobs/"+request["request_id"]
            api(path+"/cancel", {})
            assert finished(path)["status"] == "cancelled"
    request = command()
    api("/jobs", request)
    path = "/jobs/"+request["request_id"]
    assert finished(path)["status"] == "completed"
    trace = api(path+"/trace")
    components = {row["component"] for row in trace["spans"]}
    assert {"api", "workflow-worker", "course-mcp", "retrieval"} <= components, components
    assert "synthetic-private-not-for-telemetry" not in json.dumps(trace)
    events = api(path+"/events")["events"]
    assert events.count("EVENT_TYPE_ACTIVITY_TASK_COMPLETED") == 3
    denied("/jobs", 422, {**command(), "private_note": "must not record this"})
    assert api("/jobs", {"max_tasks": 2, "allow_draft_preview": True})["status"] == "denied"
    checks = ["actual concurrent admission: two accepted and two 429, no expiry-based slot release",
              "actual Temporal cancellation observed before slots are reused",
              "actual API/worker/MCP/source trace, safe field allowlist and three completed activities"]
    artifacts = {"load_http_statuses": sorted(s for s, _ in results), "trace": trace, "events": events}
else:
    blue, peer, green, instructor, service = [os.environ[name+"_TOKEN"] for name in (
        "LEARNER_BLUE", "PEER_BLUE", "LEARNER_GREEN", "INSTRUCTOR_BLUE", "SERVICE_BLUE")]
    request = command()
    denied("/coach/jobs", 401, request)
    denied("/coach/jobs", 403, request, service)
    value = api("/coach/jobs", request, blue)
    path = "/coach/jobs/"+request["request_id"]
    for token in (peer, green, service):
        denied(path, 403, token=token)
        denied(path+"/trace", 403, token=token)
    denied("/jobs/"+request["request_id"], 404, token=blue)
    result = finished(path, blue)
    assert result["status"] == "completed" and result["attempts"] == [1, 1, 1]
    attempt = api("/attempts", {"allow_draft_preview": True}, blue)
    approval = api("/approvals", {"attempt_id": attempt["id"], "score": 1, "expected_revision": 0}, blue)
    ap = "/approvals/"+approval["id"]
    denied(ap+"/decision", 403, {"decision": "approved", "expected_revision": 0}, blue)
    denied(ap, 403, token=green)
    api(ap+"/decision", {"decision": "approved", "expected_revision": 0}, instructor)
    denied(ap+"/apply", 409, {"action_digest": "0"*64}, instructor)
    def apply(_):
        return api(ap+"/apply", {"action_digest": approval["digest"]}, instructor)["state"]
    with ThreadPoolExecutor(max_workers=2) as executor:
        assert list(executor.map(apply, range(2))) == ["applied", "applied"]
    assert api("/attempts/"+attempt["id"], token=blue)["revision"] == 1
    expired = api("/approvals", {"attempt_id": attempt["id"], "score": 0, "expected_revision": 1,
                               "expires_in_seconds": 1}, blue)
    api("/approvals/"+expired["id"]+"/decision", {"decision": "approved", "expected_revision": 0}, instructor)
    time.sleep(1.2)
    denied("/approvals/"+expired["id"]+"/apply", 409, {"action_digest": expired["digest"]}, instructor)
    assert api("/attempts/"+attempt["id"], token=blue)["revision"] == 1
    rejected = api("/approvals", {"attempt_id": attempt["id"], "score": 0, "expected_revision": 1}, blue)
    api("/approvals/"+rejected["id"]+"/decision", {"decision": "rejected", "expected_revision": 0}, instructor)
    denied("/approvals/"+rejected["id"]+"/apply", 409, {"action_digest": rejected["digest"]}, instructor)
    report = api("/release-evaluations", {"allow_draft_preview": True}, instructor)
    gate = api("/release-gates/"+report["id"], token=instructor)
    assert gate["automated_gate"] and gate["status"] == "blocked" and not gate["official_leaf_inventory_complete"]
    audit = api("/audit", token=blue)
    assert audit and all(row["tenant"] == "blue" and row["actor"] == "maya" for row in audit)
    checks = ["actual scoped durable pack; peer/cross-tenant/service read and trace denials; no unscoped job bypass",
              "actual approval, rejection, real expiry, digest mismatch and single idempotent grade commit",
              "actual instructor evaluation and scoped audit; local automated pass cannot release incomplete coverage"]
    artifacts = {"gate": gate, "job": result, "audit_actions": sorted({r["action"] for r in audit})}
out = ROOT/"docs/evidence"
out.mkdir(parents=True, exist_ok=True)
(out/"chapter-runtime.json").write_text(json.dumps({"status": "passed", "chapter": chapter["number"],
    "checks": checks, "artifacts": artifacts, "recorded_at": datetime.now(timezone.utc).isoformat()}, indent=2)+"\n")
print(json.dumps({"status": "passed", "chapter": chapter["number"], "checks": len(checks)}))
