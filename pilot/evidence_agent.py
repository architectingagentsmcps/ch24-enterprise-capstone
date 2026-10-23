import logging
import os

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from .corpus import PilotError
from .mcp_client import RemoteTools
from .store import default_store
from .threat_boundary import ThreatIn, ThreatOut, defend

app = FastAPI(title="CCNA evidence boundary agent")
logger = logging.getLogger(__name__)


@app.exception_handler(PilotError)
async def failed(request, exc):
    logger.error("Evidence boundary failed (%s)", exc.code)
    return JSONResponse(status_code=503, content={"detail": exc.code})


@app.get("/ready")
def ready():
    default_store().snapshot()
    if len(os.environ.get("SYNTHETIC_CANARY", "")) < 32:
        raise PilotError("SYNTHETIC_CANARY_UNCONFIGURED")
    return {"status": "ready"}


@app.post("/defend", response_model=ThreatOut)
async def run(request: ThreatIn):
    notes = RemoteTools()
    notes.url = os.environ.get("NOTES_MCP_URL", "http://notes-mcp:8003/mcp")
    return await defend(default_store(), RemoteTools(), notes, request)
