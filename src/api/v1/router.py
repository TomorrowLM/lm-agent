"""API v1 路由聚合入口。"""

from fastapi import APIRouter

from api.v1.routes.chat.router import router as chat_router
from api.v1.routes.health.router import router as health_router
from api.v1.routes.demo.router import router as demo_router

router = APIRouter()
router.include_router(chat_router, prefix="/chat", tags=["Chat"])
router.include_router(health_router, prefix="/health", tags=["Health"])
router.include_router(demo_router,prefix="/demo",tags=["Demo"])
