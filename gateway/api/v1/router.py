from fastapi import APIRouter

from gateway.api.v1.endpoints import chat, health

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(chat.router, prefix="", tags=["chat"])
