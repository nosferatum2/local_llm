import logging

from fastapi import APIRouter

from gateway.api.deps import WorkerClientDep
from shared.schemas import HealthStatus

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def health(client: WorkerClientDep) -> dict:
    try:
        worker_health = await client.health()
    except Exception as e:
        logger.warning("Worker health check failed: %s", e)
        worker_health = HealthStatus(status="unreachable", model_loaded=False, model_path=None)

    gateway_status = "ok"
    if worker_health.status != "ok":
        gateway_status = "degraded"

    return {
        "status": gateway_status,
        "gateway": "ok",
        "worker": worker_health.model_dump(),
    }
