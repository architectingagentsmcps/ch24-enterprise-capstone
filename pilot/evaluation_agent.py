"""One container for the deterministic evaluation agent, with no write capability."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
import logging

from .corpus import PilotError
from .evaluation import EvalIn, EvalOut, evaluate
from .mcp_client import RemoteTools
from .store import default_store

app = FastAPI(title="Bounded evaluation agent")
logger = logging.getLogger(__name__)


@app.exception_handler(PilotError)
async def tool_error(request, error):
    logger.error("Evaluation dependency failed (%s)", error.code)
    return JSONResponse(status_code=503, content={"detail": error.code})


@app.exception_handler(SQLAlchemyError)
async def database_error(request, error):
    logger.error("Evaluation database failed (%s)", type(error).__name__)
    return JSONResponse(status_code=503, content={"detail": "DATABASE_UNAVAILABLE"})


@app.get("/ready")
def ready():
    default_store().snapshot()
    return {"status": "ready"}


@app.post("/evaluate", response_model=EvalOut)
async def run(request: EvalIn):
    return await evaluate(default_store(), RemoteTools(), request)
