import logging

import httpx

from gateway.core.config import settings
from shared.schemas import GenerateRequest, GenerateResponse, HealthStatus

logger = logging.getLogger(__name__)


class WorkerClient:
    def __init__(self) -> None:
        self.client = httpx.AsyncClient(
            base_url=settings.WORKER_URL,
            timeout=settings.WORKER_TIMEOUT,
        )

    async def health(self) -> HealthStatus:
        response = await self.client.get("/v1/health")
        response.raise_for_status()
        return HealthStatus(**response.json())

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        response = await self.client.post("/v1/generate", json=request.model_dump())
        response.raise_for_status()
        return GenerateResponse(**response.json())

    async def generate_stream(self, request: GenerateRequest):
        async with self.client.stream(
            "POST",
            "/v1/generate",
            json=request.model_dump(),
        ) as response:
            response.raise_for_status()
            async for chunk in response.aiter_raw():
                yield chunk

    async def close(self) -> None:
        await self.client.aclose()


worker_client = WorkerClient()
