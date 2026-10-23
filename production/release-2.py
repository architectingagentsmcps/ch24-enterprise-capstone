"""Release two adds an instructor-only persisted operations checkpoint."""

from uuid import uuid4

from sqlalchemy import text

from .authorization import authenticate, require
from .store import default_store


def register(app):
    @app.post("/ops/checkpoints")
    def checkpoint():
        require(authenticate(None, None), ("instructor",))
        identity = str(uuid4())
        with default_store().engine.begin() as connection:
            recorded = connection.execute(text(
                "INSERT INTO production_checkpoints (id, recorded_at) VALUES (:id, CURRENT_TIMESTAMP) "
                "RETURNING recorded_at"), {"id": identity}).scalar_one()
        return {"id": identity, "recorded_at": recorded.isoformat()}

    return app
