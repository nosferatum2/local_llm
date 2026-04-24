import logging
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from shared.schemas import HealthStatus
from worker.services.llm_engine import LLMEngine

logger = logging.getLogger(__name__)
router = APIRouter()


def get_llm_engine(request: Request) -> LLMEngine:
    engine = getattr(request.app.state, "llm_engine", None)
    return engine


LLMEngineDep = Annotated[LLMEngine | None, Depends(get_llm_engine)]


@router.get("/health")
async def health(request: Request, engine: LLMEngineDep) -> HealthStatus:
    loaded = engine is not None and engine.model is not None
    startup_error = getattr(request.app.state, "startup_error", None)
    return HealthStatus(
        status="ok" if loaded else "degraded",
        model_loaded=loaded,
        model_path=engine.model.model_path if loaded and engine.model else None,
        error=startup_error,
    )
