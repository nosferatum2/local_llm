import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from worker.api.v1.router import router as v1_router
from worker.core.config import settings
from worker.core.logging import configure_logging
from worker.services.llm_engine import LLMEngine

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    logger.info("Worker starting up...")
    engine = LLMEngine()
    app.state.llm_engine = engine
    app.state.startup_error = None
    loop = asyncio.get_running_loop()

    try:
        await loop.run_in_executor(None, engine.load)
    except Exception as exc:
        app.state.startup_error = str(exc)
        logger.exception("Worker model initialization failed")

    logger.info("Worker ready on port %d", settings.WORKER_PORT)
    yield

    logger.info("Worker shutting down...")
    engine.shutdown()
    logger.info("Worker shut down complete")


app = FastAPI(
    title="LLM Worker",
    description="Local Qwen 7B inference worker",
    version="0.1.0",
    lifespan=lifespan,
)
app.include_router(v1_router, prefix="/v1")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("worker.main:app", host="0.0.0.0", port=settings.WORKER_PORT, log_level="info")
