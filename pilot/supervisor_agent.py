import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from .corpus import PilotError
from .delegation import Children, TutorIn, TutorOut, run_tutor
from .mcp_client import RemoteTools
from .store import default_store

app = FastAPI(title="CCNA bounded supervisor")
logger = logging.getLogger(__name__)


@app.exception_handler(PilotError)
async def failed(request, exc):
    logger.error("Supervisor failed (%s)", exc.code)
    return JSONResponse(status_code=503, content={"detail": exc.code})


@app.get("/ready")
def ready():
    default_store().snapshot()
    return {"status": "ready"}


@app.post("/delegate", response_model=TutorOut)
async def delegate(request: TutorIn):
    return await run_tutor(default_store(), RemoteTools(), Children(), request)
