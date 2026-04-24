import logging
import time
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from starlette.responses import StreamingResponse

from shared.schemas import (
    Choice,
    GenerateRequest,
    GenerateResponse,
    GenerateStreamChunk,
    Message,
    Role,
    Usage,
)
from worker.core.config import settings
from worker.services.llm_engine import LLMEngine

logger = logging.getLogger(__name__)
router = APIRouter()


def get_llm_engine(request: Request) -> LLMEngine:
    engine: LLMEngine | None = getattr(request.app.state, "llm_engine", None)
    if engine is None or engine.model is None:
        raise HTTPException(status_code=503, detail="LLM engine not available")
    return engine


LLMEngineDep = Annotated[LLMEngine, Depends(get_llm_engine)]


def _sse_event(payload: str) -> bytes:
    return f"data: {payload}\n\n".encode()


@router.post("/generate", response_model=GenerateResponse)
async def generate(request: GenerateRequest, engine: LLMEngineDep) -> GenerateResponse | StreamingResponse:
    if request.max_tokens > settings.MAX_TOKENS:
        raise HTTPException(
            status_code=422,
            detail=f"max_tokens exceeds worker limit of {settings.MAX_TOKENS}",
        )

    messages = [{"role": m.role.value, "content": m.content} for m in request.messages]
    model_name = request.model
    created = int(time.time())
    request_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"

    if request.stream:

        async def event_generator():
            async for chunk in engine.generate_stream(
                messages=messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
                top_p=request.top_p,
            ):
                delta_content = chunk["choices"][0]["delta"].get("content", "") if chunk["choices"] else ""
                choice = Choice(
                    index=0,
                    delta=Message(role=Role.ASSISTANT, content=delta_content) if delta_content else None,
                    finish_reason=chunk["choices"][0].get("finish_reason") if chunk["choices"] else None,
                )
                data = GenerateStreamChunk(
                    id=request_id,
                    created=created,
                    model=model_name,
                    choices=[choice],
                )
                yield _sse_event(data.model_dump_json())

            final = GenerateStreamChunk(
                id=request_id,
                created=created,
                model=model_name,
                choices=[Choice(index=0, delta=None, finish_reason="stop")],
            )
            yield _sse_event(final.model_dump_json())
            yield _sse_event("[DONE]")

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    result = await engine.generate(
        messages=messages,
        max_tokens=request.max_tokens,
        temperature=request.temperature,
        top_p=request.top_p,
    )

    choice_data = result["choices"][0]
    usage_data = result.get("usage", {})

    return GenerateResponse(
        id=request_id,
        created=created,
        model=model_name,
        choices=[
            Choice(
                index=0,
                message=Message(
                    role=Role.ASSISTANT,
                    content=choice_data["message"]["content"],
                ),
                finish_reason=choice_data.get("finish_reason"),
            ),
        ],
        usage=Usage(
            prompt_tokens=usage_data.get("prompt_tokens", 0),
            completion_tokens=usage_data.get("completion_tokens", 0),
            total_tokens=usage_data.get("total_tokens", 0),
        ),
    )
