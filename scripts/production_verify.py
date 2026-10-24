"""Execute synthetic identity, approval and workflow checks against the isolated HTTPS stack."""

import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
import hashlib
import html
import json
import os
from pathlib import Path
import re
import secrets
import ssl
import subprocess
import time
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4

import httpx

from production_login import callback, challenge
from production_setup import ROOT, source_hash, source_manifest


class Rehearsal:
    def __init__(self, env):
        self.env = env.expanduser().resolve()
        self.private = self.env.parent
        if (not self.private.is_relative_to((Path.home() / ".local/share/aia-production").resolve())
                or self.private.stat().st_mode & 0o077):
            raise ValueError("Only a private, isolated rehearsal environment is accepted")
        self.config = dict(line.split("=", 1) for line in self.env.read_text().splitlines() if line)
        if not re.fullmatch(r"aiaprod-[a-f0-9]{8}", self.config["REHEARSAL_PROJECT"]):
            raise ValueError("Not an isolated rehearsal project")
        self.base = "https://localhost:19443"
        self.issuer = "https://localhost:19444/realms/coach"
        self.client = httpx.Client(verify=ssl.create_default_context(cafile=self.private / "ca.crt"),
                                   timeout=20, trust_env=False)
        self.tokens = {}
        self.checks = []

    def compose(self, *args, input=None, capture=True):
        return subprocess.run(
            ["docker", "compose", "--env-file", str(self.env), "-f",
             str(ROOT / "compose.production.yaml"), *args], cwd=ROOT,
            input=input, check=True, stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None)

    def secret(self, name):
        return (self.private / name).read_text().strip()

    def token(self, user):
        response = self.client.post(self.issuer + "/protocol/openid-connect/token", data={
            "client_id": "coach-acceptance", "grant_type": "password",
            "username": user, "password": self.secret(user)})
        if response.is_error:
            error = response.json()
            raise ValueError("Synthetic login rejected: " + str(error.get("error_description", error.get("error"))))
        self.tokens[user] = response.json()
        return self.tokens[user]

    def request(self, method, path, user=None, **kwargs):
        headers = {"Authorization": "Bearer " + self.tokens[user]["access_token"]} if user else {}
        return self.client.request(method, self.base + path, headers=headers, **kwargs)

    def expect(self, name, response, status):
        if response.status_code != status:
            raise AssertionError(f"{name}: expected HTTP {status}, got {response.status_code}")
        self.checks.append({"check": name, "status": "passed", "http_status": status})
        return response.json()

    def pkce(self):
        state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
        redirect = "http://127.0.0.1:19446/callback"
        response = self.client.get(self.issuer + "/protocol/openid-connect/auth?" + urlencode({
            "client_id": "coach-reader", "response_type": "code", "scope": "openid",
            "redirect_uri": redirect, "state": state, "code_challenge": challenge(verifier),
            "code_challenge_method": "S256"}))
        response.raise_for_status()
        form = re.search(r'<form\b[^>]*\baction="([^"]+)"', response.text)
        if form is None:
            raise ValueError("Expected the synthetic Keycloak login form")
        response = self.client.post(html.unescape(form[1]), data={
            "username": "maya", "password": self.secret("maya"), "credentialId": ""})
        if response.status_code != 302:
            raise AssertionError("PKCE synthetic login did not produce an authorization-code redirect")
        code = callback(urlsplit(response.headers["location"]).query, state)
        response = self.client.post(self.issuer + "/protocol/openid-connect/token", data={
            "client_id": "coach-reader", "grant_type": "authorization_code",
            "redirect_uri": redirect, "code": code, "code_verifier": verifier})
        response.raise_for_status()
        token = response.json()["access_token"]
        self.expect("authorization-code-pkce", self.client.get(
            self.base + "/identity", headers={"Authorization": "Bearer " + token}), 200)

    def verify(self):
        started = time.monotonic()
        ready = self.expect("dependency-readiness", self.request("GET", "/ready"), 200)
        expected_build = source_hash() + ":release-" + self.config.get("CAPSTONE_RELEASE", "1")
        if ready["build"] != expected_build:
            raise ValueError("Running build differs from source; run production_deploy.py before verification")
        for name in ("maya", "jamal", "lee", "instructor"):
            self.token(name)
            self.expect("real-oidc-" + name, self.request("GET", "/identity", name), 200)
        try:
            with httpx.Client(timeout=5, trust_env=False) as untrusted:
                untrusted.get(self.base + "/ready")
        except httpx.ConnectError as error:
            if "CERTIFICATE_VERIFY_FAILED" not in str(error):
                raise
            self.checks.append({"check": "untrusted-ca-rejected", "status": "passed"})
        else:
            raise AssertionError("Rehearsal TLS was trusted without its explicit local CA")
        self.expect("no-token", self.request("GET", "/identity"), 401)
        self.expect("legacy-token-rejected", self.client.get(self.base + "/identity", headers={
            "Authorization": "Bearer fictional-issued-token"}), 401)
        self.expect("shared-history-not-exposed", self.request("GET", "/comparisons", "maya"), 404)
        for service in ("api", "course-mcp", "workflow-worker", "evaluation-agent"):
            self.compose("exec", "-T", service, "python", "-c",
                "from pathlib import Path; assert not Path('/run/secrets/owner').exists()")
        self.checks.append({"check": "migration-secret-not-mounted-in-runtime", "status": "passed"})
        self.pkce()
        attempt = self.expect("create-attempt", self.request(
            "POST", "/attempts", "maya", json={"allow_draft_preview": True}), 200)
        for name in ("jamal", "lee"):
            self.expect("deny-attempt-" + name, self.request(
                "GET", "/attempts/" + attempt["id"], name), 403)
        approval = self.expect("request-approval", self.request("POST", "/approvals", "maya", json={
            "attempt_id": attempt["id"], "score": 1, "expected_revision": 0}), 200)
        path = "/approvals/" + approval["id"]
        decision = {"decision": "approved", "expected_revision": 0}
        self.expect("deny-self-approval", self.request("POST", path + "/decision", "maya", json=decision), 403)
        self.expect("instructor-approval", self.request(
            "POST", path + "/decision", "instructor", json=decision), 200)
        self.expect("deny-changed-digest", self.request("POST", path + "/apply", "instructor", json={
            "action_digest": "0" * 64}), 409)
        for number in range(2):
            self.expect("idempotent-apply-" + str(number), self.request(
                "POST", path + "/apply", "instructor", json={"action_digest": approval["digest"]}), 200)
        revised = self.expect("read-revised-attempt", self.request(
            "GET", "/attempts/" + attempt["id"], "maya"), 200)
        if revised["revision"] != 1:
            raise AssertionError("Idempotent replay changed grade revision")
        self.expect("deny-learner-evaluation", self.request(
            "POST", "/release-evaluations", "maya", json={"allow_draft_preview": True}), 403)
        evaluation = self.expect("instructor-evaluation", self.request(
            "POST", "/release-evaluations", "instructor", json={"allow_draft_preview": True}), 200)
        gate = self.expect("honest-release-gate", self.request(
            "GET", "/release-gates/" + evaluation["id"], "instructor"), 200)
        if gate["status"] != "blocked":
            raise AssertionError("Local automation incorrectly unblocked release")
        self.expect("mcp-requires-identity", self.client.post(
            "https://localhost:19445/mcp", json={}), 401)
        worker = self.client.post(self.issuer + "/protocol/openid-connect/token",
            auth=("coach-worker", self.secret("worker")), data={"grant_type": "client_credentials"})
        worker.raise_for_status()
        self.expect("mcp-service-cannot-call-api", self.client.get(self.base + "/identity", headers={
            "Authorization": "Bearer " + worker.json()["access_token"]}), 401)
        requests = [{"request_id": str(uuid4()), "fixture": "pause",
                     "allow_draft_preview": True} for _ in range(4)]
        with ThreadPoolExecutor(max_workers=4) as pool:
            responses = list(pool.map(
                lambda body: self.request("POST", "/coach/jobs", "maya", json=body), requests))
        if sorted(result.status_code for result in responses) != [200, 200, 429, 429]:
            raise AssertionError("Four-request admission did not enforce exactly two active jobs")
        self.checks.append({"check": "four-request-two-slot-admission", "status": "passed"})
        for request, response in zip(requests, responses):
            if response.status_code == 200:
                job_id = request["request_id"]
                self.expect("deny-coaching-nonterminal-pack", self.request(
                    "POST", "/coach/jobs/" + job_id + "/brief", "maya", json={}), 409)
                self.expect("deny-cross-tenant-job", self.request(
                    "GET", "/coach/jobs/" + job_id, "lee"), 403)
                self.expect("cancel-admitted-job", self.request(
                    "POST", "/coach/jobs/" + job_id + "/cancel", "maya"), 200)
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    result = self.request("GET", "/coach/jobs/" + job_id, "maya")
                    result.raise_for_status()
                    if result.json()["status"] in ("cancelled", "completed", "failed"):
                        break
                    time.sleep(0.5)
                else:
                    raise AssertionError("Cancellation never reached a terminal workflow state")
                if result.json()["status"] != "cancelled":
                    raise AssertionError("Pause fixture did not reach the expected cancelled state")
                self.checks.append({"check": "workflow-cancellation-terminal", "status": "passed"})
        self.token("maya")
        self.token("jamal")
        self.token("lee")
        job_id = str(uuid4())
        self.expect("start-coaching-pack", self.request("POST", "/coach/jobs", "maya", json={
            "request_id": job_id, "allow_draft_preview": True}), 200)
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            result = self.request("GET", "/coach/jobs/" + job_id, "maya")
            result.raise_for_status()
            if result.json()["status"] == "completed":
                break
            if result.json()["status"] not in ("running", "pending"):
                raise AssertionError("Coaching source pack did not complete")
            time.sleep(0.5)
        else:
            raise TimeoutError("Coaching source pack did not complete within 60 seconds")
        for focus in ("lesson", "subnet", "practice"):
            brief = self.expect("langchain-langgraph-coaching-" + focus, self.request(
                "POST", "/coach/jobs/" + job_id + "/brief", "maya", json={"focus": focus}), 200)
            if (brief["graph_path"] != ["prepare", focus, "verify"] or brief["provider_calls"] != 0
                    or brief["protected_writes"] != 0
                    or brief["explanation"] != brief["evidence"][0]["quote"]):
                raise AssertionError("Coaching evidence/path contract failed")
            if focus == "subnet" and "Usable hosts: 62" not in brief["explanation"]:
                raise AssertionError("Verified subnet was not carried into the coaching brief")
        for user in ("jamal", "lee"):
            self.expect("deny-coaching-scope-" + user, self.request(
                "POST", "/coach/jobs/" + job_id + "/brief", user, json={}), 403)
        self.expect("deny-coaching-missing-bearer", self.request(
            "POST", "/coach/jobs/" + job_id + "/brief", json={}), 401)
        self.expect("deny-coaching-grade-field", self.request(
            "POST", "/coach/jobs/" + job_id + "/brief", "maya", json={"score": 1}), 422)
        logout = self.client.post(self.issuer + "/protocol/openid-connect/logout", data={
            "client_id": "coach-acceptance", "refresh_token": self.tokens["lee"]["refresh_token"]})
        if logout.status_code != 204:
            raise AssertionError("Identity logout failed")
        self.expect("revocation-effective-online", self.request("GET", "/identity", "lee"), 401)
        expiry_deadline = time.monotonic() + self.tokens["jamal"]["expires_in"] + 1
        time.sleep(max(0, expiry_deadline - time.monotonic()))
        self.expect("expired-access-token-rejected", self.request("GET", "/identity", "jamal"), 401)
        self.compose("stop", "identity")
        self.expect("identity-outage-fails-closed", self.request("GET", "/identity", "maya"), 503)
        self.expect("identity-outage-not-ready", self.request("GET", "/ready"), 503)
        self.compose("up", "-d", "identity")
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            readiness = self.request("GET", "/ready")
            if readiness.status_code == 200:
                self.expect("identity-restored-ready", readiness, 200)
                break
            time.sleep(1)
        else:
            raise TimeoutError("Identity dependency did not recover within 90 seconds")
        containers = self.compose("ps", "-q").stdout.decode().split()
        runtime_images = subprocess.check_output(
            ["docker", "inspect", "--format", "{{.Name}} {{.Image}}", *containers]).decode().splitlines()
        final_source = source_hash()
        if final_source != expected_build.rsplit(":release-", 1)[0]:
            raise ValueError("Source changed during verification; rebuild and repeat the rehearsal")
        return {"scope": "Executed local synthetic-persona rehearsal, not recruited human research",
                "status": "passed", "checks": self.checks,
                "duration_seconds": round(time.monotonic() - started, 3),
                "source_sha256": source_hash(), "running_build": ready["build"],
                "source_files": source_manifest(),
                "runtime_images": runtime_images,
                "schema_versions": ready["schema_versions"],
                "preserved": {"attempt_id": attempt["id"], "approval_id": approval["id"],
                              "grade_revision": revised["revision"]},
                "pending": ["Cloud rollout and IAM", "Live-model qualification",
                            "Independent technical and fresh-reader review",
                            "Continuous-backup/region-failure RPO and RTO",
                            "Private-network TLS for PostgreSQL and Temporal",
                            "Measured sustained-load service objectives"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("environment", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    rehearsal = Rehearsal(args.environment)
    try:
        report = rehearsal.verify()
    finally:
        rehearsal.client.close()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "checks": len(report["checks"])}))
