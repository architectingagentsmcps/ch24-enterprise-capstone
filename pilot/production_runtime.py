"""Entrypoints and versioned, additive migrations for the isolated rehearsal."""

import argparse
import hashlib
import os
import ssl

import httpx
from sqlalchemy import inspect, text
import uvicorn

from .production_identity import secret


MIGRATIONS = {
    1: "CREATE TABLE production_release (id integer PRIMARY KEY, release_id text NOT NULL)",
    2: "CREATE TABLE production_checkpoints (id text PRIMARY KEY, recorded_at timestamptz NOT NULL)",
}


def migrate(store, target):
    if target not in MIGRATIONS:
        raise ValueError("Unknown migration target")
    with store.engine.connect() as lock:
        lock.execute(text("SELECT pg_advisory_lock(241026)"))
        try:
            _migrate_locked(store, target)
        finally:
            lock.execute(text("SELECT pg_advisory_unlock(241026)"))


def _migrate_locked(store, target):
    with store.engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE IF NOT EXISTS production_migrations "
            "(version integer PRIMARY KEY, checksum text NOT NULL)"))
        existing = dict(connection.execute(text(
            "SELECT version, checksum FROM production_migrations")).all())
        if any(version not in MIGRATIONS for version in existing):
            raise ValueError("Database schema is newer than this release supports")
        if sorted(existing) != list(range(1, len(existing) + 1)):
            raise ValueError("Database migration history has a gap")
        for version, sql in MIGRATIONS.items():
            digest = hashlib.sha256(sql.encode()).hexdigest()
            if version in existing and existing[version] != digest:
                raise ValueError("An already-applied migration changed")
            if version <= target and version not in existing:
                connection.execute(text(sql))
                connection.execute(text(
                    "INSERT INTO production_migrations VALUES (:version,:digest)"),
                    {"version": version, "digest": digest})
    seed_needed = not inspect(store.engine).has_table("documents")
    if not seed_needed:
        with store.engine.connect() as connection:
            seed_needed = (connection.execute(text("SELECT count(*) FROM documents")).scalar_one() == 0
                           and connection.execute(text("SELECT count(*) FROM curriculum")).scalar_one() == 0)
    if seed_needed:
        store.seed()
    from .capstone import initialize
    initialize(store)
    store.snapshot()
    with store.engine.begin() as connection:
        connection.execute(text("GRANT USAGE ON SCHEMA public TO coach_app"))
        connection.execute(text("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO coach_app"))
        connection.execute(text("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO coach_app"))


def api_app():
    from .api import create_app
    from .store import default_store
    app = create_app()
    app.root_path = ""

    @app.get("/ready")
    async def ready():
        from fastapi import HTTPException
        from sqlalchemy.exc import SQLAlchemyError
        from .corpus import PilotError
        try:
            store = default_store()
            store.snapshot()
            with store.engine.connect() as connection:
                history = dict(connection.execute(text(
                    "SELECT version, checksum FROM production_migrations ORDER BY version")).all())
            versions = list(history)
            target = int(os.environ["SCHEMA_TARGET"])
            if (target not in MIGRATIONS or versions != list(range(1, len(versions) + 1))
                    or not versions or target not in versions or max(versions) > max(MIGRATIONS)):
                raise HTTPException(503, "SCHEMA_INCOMPATIBLE")
            if any(history[version] != hashlib.sha256(MIGRATIONS[version].encode()).hexdigest()
                   for version in versions):
                raise HTTPException(503, "SCHEMA_CHECKSUM_MISMATCH")
            async with httpx.AsyncClient(
                    verify=ssl.create_default_context(cafile=os.environ["PRODUCTION_CA_FILE"]),
                    timeout=3, trust_env=False) as client:
                response = await client.get(os.environ["OIDC_DISCOVERY_URL"])
                response.raise_for_status()
            if response.json().get("issuer") != os.environ["OIDC_ISSUER"]:
                raise HTTPException(503, "ISSUER_CONFIGURATION_MISMATCH")
        except (SQLAlchemyError, PilotError, httpx.HTTPError, ValueError) as error:
            import logging
            logging.getLogger(__name__).error("Readiness failed (%s)", type(error).__name__)
            raise HTTPException(503, "PRODUCTION_DEPENDENCY_UNAVAILABLE") from error
        return {"status": "ready", "build": os.environ["CAPSTONE_BUILD_ID"],
                "schema_versions": versions, "scope": "Local rehearsal; not production sign-off"}

    from .production_release import register
    register(app)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("service", choices=("migrate", "api", "mcp", "worker", "evaluation", "study"))
    args = parser.parse_args()
    os.environ["PGPASSWORD"] = secret("PGPASSWORD")
    if args.service == "migrate":
        from .store import Store
        migrate(Store(), int(os.environ["SCHEMA_TARGET"]))
    elif args.service == "worker":
        import asyncio
        from .recovery_worker import main as worker
        asyncio.run(worker())
    elif args.service == "api":
        uvicorn.run(api_app(), host="0.0.0.0", port=8000, proxy_headers=False,
                    ssl_keyfile="/run/tls/server.key", ssl_certfile="/run/tls/server.crt")
    elif args.service == "mcp":
        from .traced_mcp import app
        from .production_identity import OIDCGuard
        app.add_middleware(OIDCGuard, audience="coach-mcp", clients=("coach-worker",))
        uvicorn.run(app, host="0.0.0.0", port=8002, proxy_headers=False,
                    ssl_keyfile="/run/tls/server.key", ssl_certfile="/run/tls/server.crt")
    else:
        module, port = (("evaluation_agent", 8008) if args.service == "evaluation"
                        else ("study_agent", 8001))
        uvicorn.run(f"pilot.{module}:app", host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
