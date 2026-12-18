"""LM Agent API 应用工厂与开发启动入口。"""

from collections.abc import Callable
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.v1.router import router as api_router
from core.config import settings
from agent.service import AgentService

AgentServiceFactory = Callable[[], AgentService]


def create_app(
    agent_service_factory: AgentServiceFactory = AgentService,
) -> FastAPI:
    """创建应用，并允许测试或部署注入 Agent 服务工厂。"""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        agent_service = agent_service_factory()
        app.state.agent_service = agent_service
        try:
            yield
        finally:
            await agent_service.close()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
