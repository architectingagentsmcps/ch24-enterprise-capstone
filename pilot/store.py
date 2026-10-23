import json
import logging
import os
from functools import lru_cache
from uuid import uuid4

from sqlalchemy import JSON, Column, MetaData, String, Table, create_engine, delete, insert, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.engine import URL

from .corpus import Document, PilotError, load_snapshot


logger = logging.getLogger(__name__)
metadata = MetaData()
documents = Table("documents", metadata, Column("id", String, primary_key=True),
                  Column("record", JSON, nullable=False))
settings = Table("curriculum", metadata, Column("id", String, primary_key=True),
                 Column("record", JSON, nullable=False))
comparisons = Table("comparisons", metadata, Column("id", String, primary_key=True),
                    Column("corpus_sha256", String, nullable=False),
                    Column("record", JSON, nullable=False))


class Store:
    def __init__(self, url=None):
        selected = url or os.environ.get("DATABASE_URL")
        if not selected:
            required = ("PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD")
            if any(not os.environ.get(name) for name in required):
                raise ValueError("Set DATABASE_URL or PGHOST/PGDATABASE/PGUSER/PGPASSWORD")
            selected = URL.create("postgresql+psycopg", host=os.environ["PGHOST"],
                                  database=os.environ["PGDATABASE"], username=os.environ["PGUSER"],
                                  password=os.environ["PGPASSWORD"], port=5432)
        self.engine = create_engine(selected, pool_pre_ping=True)

    def seed(self):
        snapshot = load_snapshot()
        metadata.create_all(self.engine)
        with self.engine.begin() as connection:
            connection.execute(delete(documents))
            connection.execute(delete(settings))
            connection.execute(insert(documents), [
                {"id": d["id"], "record": d} for d in snapshot["documents"]])
            connection.execute(insert(settings).values(id="active", record={
                **snapshot["metadata"], "corpus_sha256": snapshot["corpus_sha256"]}))

    def snapshot(self):
        try:
            with self.engine.connect() as connection:
                records = connection.execute(select(documents.c.record).order_by(documents.c.id)
                                             .limit(129)).scalars().all()
                info = connection.execute(select(settings.c.record)).scalar_one_or_none()
            if not info or not records or len(records) > 128:
                raise PilotError("CORPUS_UNAVAILABLE")
            for record in records:
                Document(**record)
            content = {"metadata": {k: v for k, v in info.items() if k != "corpus_sha256"},
                       "documents": sorted(records, key=lambda d: d["id"])}
            original = load_snapshot()
            expected = {**original, "documents": sorted(original["documents"], key=lambda d: d["id"])}
            if (content["metadata"] != expected["metadata"]
                    or content["documents"] != expected["documents"]
                    or info["corpus_sha256"] != original["corpus_sha256"]):
                raise PilotError("EVIDENCE_INVALID")
            return {"metadata": info, "documents": records}
        except SQLAlchemyError as exc:
            logger.error("Corpus database unavailable (%s)", type(exc).__name__)
            raise PilotError("DATABASE_UNAVAILABLE") from exc

    def save(self, result):
        identity = str(uuid4())
        source_hash = self.snapshot()["metadata"]["corpus_sha256"]
        try:
            with self.engine.begin() as connection:
                connection.execute(insert(comparisons).values(
                    id=identity, corpus_sha256=source_hash, record=result))
        except SQLAlchemyError as exc:
            logger.error("Comparison persistence failed (%s)", type(exc).__name__)
            raise PilotError("DATABASE_UNAVAILABLE") from exc
        return {"id": identity, **result}

    def history(self):
        try:
            with self.engine.connect() as connection:
                rows = connection.execute(select(comparisons).limit(20)).mappings().all()
            return [{"id": r["id"], "corpus_sha256": r["corpus_sha256"], **r["record"]} for r in rows]
        except SQLAlchemyError as exc:
            logger.error("Comparison history unavailable (%s)", type(exc).__name__)
            raise PilotError("DATABASE_UNAVAILABLE") from exc


@lru_cache(maxsize=1)
def default_store():
    return Store()


if __name__ == "__main__":
    from .chapter_features import initialize
    database = Store()
    database.seed()
    initialize(database)
    print(json.dumps({"status": "seeded", "scope": "original pilot fixtures"}))
