import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware

from gateway.api.v1.router import router as v1_router
from gateway.core.config import settings
from gateway.core.logging import configure_logging
from gateway.middleware.json_sanitize import JSONSanitizeMiddleware
from gateway.services.worker_client import worker_client

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    logger.info("Gateway starting up...")

    async def health_poll():
        while True:
            try:
                status = await worker_client.health()
                logger.debug("Worker health: %s", status.status)
            except Exception as e:
                logger.warning("Worker health check failed: %s", e)
            await asyncio.sleep(settings.WORKER_HEALTH_INTERVAL)

    poll_task = asyncio.create_task(health_poll())
    logger.info("Gateway ready on port %d", settings.GATEWAY_PORT)
    yield
    poll_task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await poll_task
    await worker_client.close()
    logger.info("Gateway shut down complete")


origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
allow_all_origins = origins == ["*"]
app = FastAPI(
    title="LLM API Gateway",
    description="OpenAI-compatible API gateway for local Qwen 7B",
    version="0.1.0",
    lifespan=lifespan,
    middleware=[
        Middleware(JSONSanitizeMiddleware),
        Middleware(
            CORSMiddleware,
            allow_origins=[] if allow_all_origins else origins,
            allow_origin_regex=".*" if allow_all_origins else None,
            allow_credentials=not allow_all_origins,
            allow_methods=["*"],
            allow_headers=["*"],
        ),
    ],
)

app.include_router(v1_router, prefix="/v1")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("gateway.main:app", host="0.0.0.0", port=settings.GATEWAY_PORT, log_level="info")
