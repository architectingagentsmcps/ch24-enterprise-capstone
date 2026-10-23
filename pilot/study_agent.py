"""One bounded study-agent service; deterministic unless explicitly configured."""

import os
import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from .azure import AzureProposer
from .core import compare
from .mcp_client import RemoteTools
from .corpus import PilotError
from .schemas import CompareIn, CompareOut, ErrorOut, HealthOut


def create_app(tools_factory=None, proposer=None):
    mode = os.environ.get("PROPOSAL_MODE", "deterministic")
    if mode not in ("deterministic", "azure"):
        raise ValueError("PROPOSAL_MODE must be deterministic or azure")
    if mode == "azure" and proposer is None:
        proposer = AzureProposer()
    app = FastAPI(title="CCNA Chapter 1 study agent", version="0.1.0")

    @app.exception_handler(PilotError)
    async def dependency_error(request, exc):
        logging.getLogger(__name__).error("Agent readiness failed (%s)", exc.code)
        return JSONResponse(status_code=503, content={"detail": exc.code})

    @app.get("/health", response_model=HealthOut)
    async def health():
        return {"status": "ready", "mode": mode}

    @app.get("/ready", response_model=HealthOut, responses={503: {"model": ErrorOut}})
    async def ready():
        tools = tools_factory("base") if tools_factory else RemoteTools()
        if not await tools.search("vlan"):
            raise PilotError("CORPUS_UNAVAILABLE")
        return {"status": "ready", "mode": mode}

    @app.post("/compare", response_model=CompareOut)
    async def compare_runs(request: CompareIn):
        factory = (lambda: tools_factory(request.scenario)) if tools_factory else (
            lambda: RemoteTools(request.scenario))
        return await compare(**request.model_dump(), tools_factory=factory, proposer=proposer)

    return app


app = create_app()
