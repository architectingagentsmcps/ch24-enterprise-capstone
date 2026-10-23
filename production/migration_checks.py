"""Executed only against a disposable rehearsal database by production_migrations.py."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os

from sqlalchemy import text

from pilot.production_identity import secret
from pilot.production_runtime import MIGRATIONS, migrate
from pilot.store import Store


def rejected(store, target, message):
    try:
        migrate(store, target)
    except ValueError as error:
        if message not in str(error):
            raise
    else:
        raise AssertionError("Invalid migration state was admitted")


def main():
    if not os.environ["PGDATABASE"].startswith("migration_"):
        raise ValueError("Refusing migration mutation outside a disposable migration database")
    os.environ["PGPASSWORD"] = secret("PGPASSWORD")
    store = Store()
    with ThreadPoolExecutor(max_workers=2) as executor:
        list(executor.map(lambda _: migrate(store, 1), range(2)))
    migrate(store, 2)
    migrate(store, 1)
    with store.engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM production_migrations")).scalar_one() == 2
    rejected(store, 99, "Unknown migration target")
    digest = hashlib.sha256(MIGRATIONS[1].encode()).hexdigest()
    with store.engine.begin() as connection:
        connection.execute(text("UPDATE production_migrations SET checksum='changed' WHERE version=1"))
    rejected(store, 2, "already-applied migration changed")
    with store.engine.begin() as connection:
        connection.execute(text("UPDATE production_migrations SET checksum=:hash WHERE version=1"), {"hash": digest})
        connection.execute(text("INSERT INTO production_migrations VALUES(3,'future')"))
    rejected(store, 2, "newer than this release")
    with store.engine.begin() as connection:
        connection.execute(text("DELETE FROM production_migrations WHERE version IN (1,3)"))
    rejected(store, 2, "history has a gap")
    print(json.dumps({"status": "passed", "checks": [
        "concurrent-initialization", "additive-upgrade", "backward-compatible-schema",
        "unknown-target-rejected", "checksum-change-rejected", "newer-schema-rejected",
        "migration-gap-rejected"]}))


if __name__ == "__main__":
    main()
