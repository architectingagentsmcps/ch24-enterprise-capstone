import logging
import os

from fastapi import HTTPException
import httpx

from .corpus import PilotError
from .evaluation import EvalOut, read_run

logger = logging.getLogger(__name__)


async def run_evaluation(store, request, tools=None):
    if not request.allow_draft_preview:
        raise HTTPException(403, "DRAFT_PREVIEW_APPROVAL_REQUIRED")
    if tools is not None:
        from .evaluation import evaluate
        return await evaluate(store, tools, request)
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(os.environ.get(
                "EVALUATION_AGENT_URL", "http://evaluation-agent:8008")+"/evaluate",
                json=request.model_dump())
            response.raise_for_status()
        result = EvalOut.model_validate_json(response.content)
        persisted = read_run(store, result.id)
        if result != persisted or result.candidate != request.candidate:
            raise ValueError("Evaluation envelope mismatch")
        return persisted
    except httpx.HTTPError as error:
        logger.error("Evaluation service failed (%s)", type(error).__name__)
        raise PilotError("EVALUATION_UNAVAILABLE") from error
    except ValueError as error:
        raise PilotError("EVALUATION_OUTPUT_INVALID") from error
