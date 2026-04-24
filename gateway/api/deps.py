from typing import Annotated

from fastapi import Depends

from gateway.services.worker_client import WorkerClient, worker_client


async def get_worker_client() -> WorkerClient:
    return worker_client


WorkerClientDep = Annotated[WorkerClient, Depends(get_worker_client)]
