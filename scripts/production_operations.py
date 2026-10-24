"""Rehearse an actual release rollback and coordinated four-database recovery locally."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
from uuid import uuid4

from production_deploy import deploy
from production_setup import source_hash, source_manifest
from production_verify import Rehearsal


DATABASES = ("coach", "identity", "temporal", "temporal_visibility")
WRITERS = ("api", "workflow-worker", "evaluation-agent", "course-mcp", "identity", "temporal")


def sql(rehearsal, service, database, statement):
    return rehearsal.compose("exec", "-T", service, "psql", "-X", "-A", "-t",
                             "-v", "ON_ERROR_STOP=1", "-U", "rehearsal_admin",
                             "-d", database, "-c", statement).stdout


def fingerprints(rehearsal, service):
    result = {}
    for database in DATABASES:
        tables = sql(rehearsal, service, database,
            "SELECT quote_ident(schemaname)||'.'||quote_ident(tablename) FROM pg_tables "
            "WHERE schemaname NOT IN ('pg_catalog','information_schema') ORDER BY 1").decode().splitlines()
        result[database] = {}
        for table in tables:
            rows = sql(rehearsal, service, database,
                f"SELECT to_jsonb(row)::text FROM {table} AS row ORDER BY to_jsonb(row)::text COLLATE \"C\"")
            result[database][table] = {"sha256": hashlib.sha256(rows).hexdigest(),
                                      "rows": len(rows.splitlines())}
        sequences = sql(rehearsal, service, database,
            "SELECT schemaname,sequencename,last_value FROM pg_sequences ORDER BY 1,2")
        result[database]["__sequences__"] = {"sha256": hashlib.sha256(sequences).hexdigest()}
    return result


def refresh(rehearsal, user):
    response = rehearsal.client.post(rehearsal.issuer + "/protocol/openid-connect/token", data={
        "client_id": "coach-acceptance", "grant_type": "refresh_token",
        "refresh_token": rehearsal.tokens[user]["refresh_token"]})
    response.raise_for_status()
    rehearsal.tokens[user] = response.json()


def rollback(rehearsal, release):
    config = rehearsal.config
    config.update(REHEARSAL_IMAGE=release["image_tag"], REHEARSAL_BUILD_ID=release["build_id"],
                  SCHEMA_TARGET="1", CAPSTONE_RELEASE="1")
    rehearsal.env.write_text("".join(f"{key}={value}\n" for key, value in config.items()))
    rehearsal.compose("up", "-d", "--no-build", "--wait", "--wait-timeout", "360", capture=False)
    container = rehearsal.compose("ps", "-q", "api").stdout.decode().strip()
    actual = subprocess.check_output(["docker", "inspect", "--format", "{{.Image}}", container]).decode().strip()
    if actual != release["image_id"]:
        raise AssertionError("Rollback did not run the exact original application image")


def run(rehearsal, normal_report):
    if rehearsal.config.get("DATABASE_SERVICE") != "postgres":
        raise ValueError("Run this one-time recovery drill only on a fresh original rehearsal database")
    baseline = json.loads(normal_report.read_text())
    if baseline["status"] != "passed":
        raise ValueError("A passed normal/adverse report is required before operations")
    if baseline["source_sha256"] != source_hash():
        raise ValueError("Normal/adverse evidence is stale; redeploy and verify this source first")
    release_one = json.loads((rehearsal.private / "release-1.json").read_text())
    rehearsal.token("instructor")
    rehearsal.expect("release-one-has-no-checkpoint", rehearsal.request(
        "POST", "/ops/checkpoints", "instructor"), 404)
    release_two = deploy(rehearsal.env, 2)
    rehearsal.config = dict(line.split("=", 1) for line in rehearsal.env.read_text().splitlines())
    rehearsal.token("instructor")
    checkpoint = rehearsal.expect("release-two-persisted-feature", rehearsal.request(
        "POST", "/ops/checkpoints", "instructor"), 200)
    if release_one["image_id"] == release_two["image_id"]:
        raise AssertionError("Candidate was not a different application artifact")
    rollback(rehearsal, release_one)
    rehearsal.token("instructor")
    rehearsal.expect("rollback-restores-old-feature-surface", rehearsal.request(
        "POST", "/ops/checkpoints", "instructor"), 404)
    ready = rehearsal.expect("old-release-reads-new-schema", rehearsal.request("GET", "/ready"), 200)
    if ready["schema_versions"] != [1, 2]:
        raise AssertionError("Rollback unexpectedly rewound or lost the additive database schema")
    checkpoint_exists = sql(rehearsal, "postgres", "coach",
        "SELECT count(*) FROM production_checkpoints WHERE id='" + checkpoint["id"] + "'").strip()
    if checkpoint_exists != b"1":
        raise AssertionError("Rollback lost candidate checkpoint data")
    privileges = sql(rehearsal, "postgres", "coach",
        "SELECT has_schema_privilege('coach_app','public','CREATE'),"
        "bool_and(has_table_privilege('coach_app','scoped_practice',privilege)) "
        "FROM unnest(ARRAY['SELECT','INSERT','UPDATE','DELETE']) AS privilege").strip()
    if privileges != b"f|t":
        raise AssertionError("Runtime database role is not DML-only")
    rehearsal.token("maya")
    request_id = str(uuid4())
    job = rehearsal.expect("create-recovery-workflow", rehearsal.request("POST", "/coach/jobs", "maya",
        json={"request_id": request_id, "fixture": "pause", "allow_draft_preview": True}), 200)
    events = rehearsal.expect("history-before-snapshot", rehearsal.request(
        "GET", "/coach/jobs/" + request_id + "/events", "maya"), 200)
    rehearsal.compose("stop", *WRITERS, capture=False)
    quiesced = time.monotonic()
    backup = rehearsal.private / ("snapshot-" + uuid4().hex)
    backup.mkdir(mode=0o700)
    before = fingerprints(rehearsal, "postgres")
    for database in DATABASES:
        dump = rehearsal.compose("exec", "-T", "postgres", "pg_dump", "-U", "rehearsal_admin",
                                 "-Fc", "-d", database).stdout
        path = backup / (database + ".dump")
        path.write_bytes(dump)
        path.chmod(0o600)
    rehearsal.compose("--profile", "recovery", "up", "-d", "--wait", "recovery-postgres", capture=False)
    for database in DATABASES:
        rehearsal.compose("exec", "-T", "recovery-postgres", "pg_restore", "--exit-on-error",
                          "-U", "rehearsal_admin", "-d", database,
                          input=(backup / (database + ".dump")).read_bytes())
    after = fingerprints(rehearsal, "recovery-postgres")
    if before != after:
        raise AssertionError("Restored rows or sequence positions differ before recovered writers start")
    rehearsal.config["DATABASE_SERVICE"] = "recovery-postgres"
    rehearsal.env.write_text("".join(f"{key}={value}\n" for key, value in rehearsal.config.items()))
    rehearsal.compose("--profile", "recovery", "up", "-d", "--no-build", "--wait",
                      "--wait-timeout", "360", capture=False)
    refresh(rehearsal, "maya")
    refresh(rehearsal, "instructor")
    recovered_session = rehearsal.expect("restored-identity-session-refresh", rehearsal.request(
        "GET", "/identity", "maya"), 200)
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        result = rehearsal.request("GET", "/coach/jobs/" + request_id, "maya")
        result.raise_for_status()
        recovered = result.json()
        if recovered["status"] == "completed":
            break
        if recovered["status"] in ("failed", "denied", "cancelled"):
            raise AssertionError("Recovered workflow terminated without completing")
        time.sleep(0.5)
    else:
        raise TimeoutError("Recovered workflow did not complete within 90 seconds")
    history = rehearsal.expect("history-after-recovery", rehearsal.request(
        "GET", "/coach/jobs/" + request_id + "/events", "maya"), 200)
    if (recovered["workflow_id"] != job["workflow_id"] or recovered["run_id"] != job["run_id"]
            or history["events"][:len(events["events"])] != events["events"]):
        raise AssertionError("Recovery did not retain the exact workflow execution and history prefix")
    brief = rehearsal.expect("verified-coaching-after-recovery", rehearsal.request(
        "POST", "/coach/jobs/" + request_id + "/brief", "maya", json={"focus": "subnet"}), 200)
    if (brief["graph_path"] != ["prepare", "subnet", "verify"]
            or "Usable hosts: 62" not in brief["explanation"]):
        raise AssertionError("Recovered workflow could not produce its verified coaching brief")
    retained = baseline["preserved"]
    attempt = rehearsal.expect("grade-after-recovery", rehearsal.request(
        "GET", "/attempts/" + retained["attempt_id"], "maya"), 200)
    approval = rehearsal.expect("approval-after-recovery", rehearsal.request(
        "GET", "/approvals/" + retained["approval_id"], "instructor"), 200)
    if attempt["revision"] != retained["grade_revision"] or approval["state"] != "applied":
        raise AssertionError("Recovery changed the applied approval or grade revision")
    duration = round(time.monotonic() - quiesced, 3)
    if duration > 300:
        raise AssertionError("Local quiesced recovery exceeded the predeclared 300-second rehearsal target")
    return {"status": "passed", "scope": "Local quiesced snapshot; not continuous-production DR",
            "source_sha256": source_hash(), "source_files": source_manifest(),
            "checks": rehearsal.checks, "releases": [release_one, release_two],
            "rollback_exact_image": True, "runtime_role_ddl_denied": True,
            "databases": before, "table_fingerprints_equal_before_writers": True,
            "local_snapshot_loss_rows": 0, "quiesced_recovery_seconds": duration,
            "quiesced_recovery_target_seconds": 300,
            "workflow_id_preserved": True, "workflow_history_prefix_preserved": True,
            "identity_session_restored": bool(recovered_session["subject"]),
            "approval_state": approval["state"], "grade_revision": attempt["revision"],
            "remaining": ["Cloud deployment/rollout", "Continuous backup and regional failover",
                          "Live-provider and sustained-load qualification", "Independent sign-off"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("environment", type=Path)
    parser.add_argument("normal_report", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    rehearsal = Rehearsal(args.environment)
    try:
        report = run(rehearsal, args.normal_report)
    finally:
        rehearsal.client.close()
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "recovery_seconds": report["quiesced_recovery_seconds"]}))
