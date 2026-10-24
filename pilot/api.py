import logging
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import JSONResponse
import httpx
from sqlalchemy.exc import SQLAlchemyError

from .corpus import PilotError
from .learning import grade, public_learning
from .schemas import (
    AnswersIn, CodeOut, CompareIn, CompareOut, CorpusOut, CurriculumOut, ErrorOut,
    GradeOut, HealthOut, HistoryOut, LearningOut, SavedComparison, PublicChapter,
)
from .store import default_store
from .chapter import SPEC
from .chapter_features import register


logger = logging.getLogger(__name__)
ERRORS = {503: {"model": ErrorOut, "description": "Database, corpus, agent, or MCP unavailable"}}


async def remote_compare(request):
    url = os.environ.get("AGENT_URL", "http://study-agent:8001")
    try:
        async with httpx.AsyncClient(timeout=100) as client:
            response = await client.post(url + "/compare", json=request.model_dump())
            response.raise_for_status()
        return CompareOut.model_validate_json(response.content).model_dump(exclude_none=False)
    except httpx.HTTPError as exc:
        logger.error("Study agent unavailable (%s)", type(exc).__name__)
        raise PilotError("AGENT_UNAVAILABLE") from exc
    except ValueError as exc:
        logger.error("Invalid study-agent output (%s)", type(exc).__name__)
        raise PilotError("AGENT_OUTPUT_INVALID") from exc


def create_app(store=None, compare_handler=remote_compare, feature_tools=None):
    app = FastAPI(title=f"CCNA Chapter {SPEC.number} API", version="0.2.0", root_path="/api",
                  responses={status: {"model": ErrorOut} for status in (401, 403, 404, 409, 429, 503)},
                  docs_url=None, redoc_url=None,
                  description="Single-user local pilot. Deterministic by default. "
                              "Run terminal failures use typed HTTP-200 envelopes; "
                              "dependency failures use HTTP 503. No live-device access.")

    def database():
        return store if store is not None else default_store()

    @app.get("/docs", include_in_schema=False)
    async def swagger():
        return get_swagger_ui_html(
            openapi_url="/api/openapi.json", title=f"CCNA Chapter {SPEC.number} API",
            swagger_js_url="/docs-assets/swagger-ui-bundle.js",
            swagger_css_url="/docs-assets/swagger-ui.css",
            swagger_favicon_url="/favicon.svg")

    @app.exception_handler(PilotError)
    async def pilot_error(request, exc):
        logger.error("Pilot request failed (%s)", exc.code)
        return JSONResponse(status_code=503, content={"detail": exc.code})

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, exc):
        logger.error("Database operation failed (%s)", type(exc).__name__)
        return JSONResponse(status_code=503, content={"detail": "DATABASE_UNAVAILABLE"})

    @app.get("/health", response_model=HealthOut, responses=ERRORS)
    def health():
        database().snapshot()
        mode = os.environ.get("PROPOSAL_MODE", "deterministic")
        if mode not in ("deterministic", "azure"):
            raise HTTPException(503, "INVALID_PROVIDER_CONFIGURATION")
        return {"status": "ready", "mode": mode}

    @app.get("/curriculum", response_model=CurriculumOut, responses=ERRORS)
    def curriculum():
        return database().snapshot()["metadata"]

    @app.get("/documents", response_model=CorpusOut, responses=ERRORS)
    def corpus():
        return database().snapshot()

    @app.post("/ingest", response_model=CurriculumOut, responses=ERRORS)
    def ingest():
        """Re-ingest the bundled snapshot only; no user file or URL is accepted."""
        database().seed()
        return database().snapshot()["metadata"]

    @app.post("/compare", response_model=SavedComparison, responses=ERRORS)
    async def comparison(request: CompareIn):
        database().snapshot()
        result = CompareOut.model_validate(await compare_handler(request)).model_dump()
        return database().save(result)

    @app.get("/comparisons", response_model=list[HistoryOut], responses=ERRORS)
    def history():
        """Return at most 20 retained comparisons (not a paginated production API)."""
        return database().history()

    @app.get("/knowledge", response_model=LearningOut)
    def knowledge():
        return public_learning()

    @app.post("/understanding", response_model=GradeOut)
    def understanding(request: AnswersIn):
        return grade(request.answers)

    @app.get("/code", response_model=list[CodeOut])
    def code():
        """Read fixed public source files, never arbitrary paths or environment values."""
        root = Path(__file__).resolve().parent
        names = ("core.py", "course_mcp.py", "study_agent.py", "chapter_features.py")
        if SPEC.number == 22:
            names += ("evaluation.py", "evaluation_agent.py", "evaluation_client.py")
        elif SPEC.number == 23:
            names += ("durable_jobs.py", "operations.py", "telemetry.py", "traced_mcp.py", "recovery_worker.py")
        elif SPEC.number == 24:
            names += ("authorization.py", "capstone.py", "durable_jobs.py", "operations.py", "telemetry.py",
                      "traced_mcp.py", "evaluation.py", "evaluation_client.py", "recovery_worker.py",
                      "study_coach.py")
        elif SPEC.number == 10:
            names += ("capabilities.py",)
        elif SPEC.number == 11:
            names += ("resource_client.py", "resources.py", "quiz_mcp.py")
        elif SPEC.number in (16, 18):
            names += ("delegation.py", "supervisor_agent.py", "explanation_agent.py",
                      "practice_agent.py", "calculation_agent.py", "team_client.py", "lab_contracts.py")
            if SPEC.number == 18:
                names += ("selection.py",)
        elif SPEC.number == 17:
            names += ("board.py", "delegation.py", "explanation_agent.py", "practice_agent.py")
        elif SPEC.number == 19:
            names += ("authorization.py",)
        elif SPEC.number == 20:
            names += ("threat_boundary.py", "evidence_agent.py", "notes_mcp.py", "untrusted_notes.py",
                      "lab_contracts.py")
        elif SPEC.number == 21:
            names += ("resilience_models.py", "job_commands.py", "recovery_workflow.py",
                      "recovery_worker.py", "lab_contracts.py")
        return [{"name": name, "source": (root / name).read_text(encoding="utf-8")} for name in names]

    @app.get("/chapter", response_model=PublicChapter)
    def chapter():
        return SPEC.model_dump(include={"number", "slug", "title", "goal", "port"})

    register(app, database, compare_handler, feature_tools)
    mode = os.environ.get("CAPSTONE_AUTH_MODE", "issued")
    if mode == "oidc":
        from .production_identity import OIDCGuard
        app.add_middleware(OIDCGuard)
    elif mode != "issued":
        raise ValueError("Unsupported CAPSTONE_AUTH_MODE")

    return app


app = create_app()
