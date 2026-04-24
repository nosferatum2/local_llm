import logging

import httpx
from fastapi import APIRouter, HTTPException
from starlette.responses import Response, StreamingResponse

from gateway.api.deps import WorkerClientDep
from shared.schemas import GenerateRequest, GenerateResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/chat/completions", response_model=GenerateResponse)
async def chat_completions(request: GenerateRequest, client: WorkerClientDep) -> Response:
    try:
        if request.stream:

            async def event_generator():
                async for chunk in client.generate_stream(request):
                    yield chunk

            return StreamingResponse(
                event_generator(),
                media_type="text/event-stream",
            )

        result = await client.generate(request)
        return result

    except httpx.HTTPStatusError as e:
        logger.error("Worker returned %d: %s", e.response.status_code, e.response.text)
        raise HTTPException(status_code=503, detail="LLM worker unavailable") from e
    except httpx.RequestError as e:
        logger.error("Worker request failed: %s", e)
        raise HTTPException(status_code=503, detail="LLM worker unreachable") from e
