"""Validate PostgreSQL migration failure cases without mutating the application database."""

import argparse
import json
from pathlib import Path
from uuid import uuid4

from production_operations import sql
from production_setup import ROOT, source_hash, source_manifest
from production_verify import Rehearsal


def run(rehearsal):
    database = "migration_" + uuid4().hex
    service = rehearsal.config.get("DATABASE_SERVICE", "postgres")
    if service not in ("postgres", "recovery-postgres"):
        raise ValueError("Unsupported rehearsal database service")
    sql(rehearsal, service, "postgres", f"CREATE DATABASE {database} OWNER coach_owner")
    try:
        result = rehearsal.compose("run", "--rm", "--no-deps",
            "-e", "PGDATABASE=" + database, "-e", "PYTHONPATH=/app",
            "-v", str(ROOT / "production") + ":/checks:ro",
            "migrate", "python", "/checks/migration_checks.py")
        report = json.loads(result.stdout)
        report.update(source_sha256=source_hash(), source_files=source_manifest(),
                      running_image=rehearsal.config["REHEARSAL_IMAGE"])
        return report
    finally:
        sql(rehearsal, service, "postgres", f"DROP DATABASE {database}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("environment", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    rehearsal = Rehearsal(args.environment)
    try:
        report = run(rehearsal)
    finally:
        rehearsal.client.close()
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
