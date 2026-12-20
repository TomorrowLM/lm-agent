"""Demo 路由聚合入口。"""

from fastapi import APIRouter

from api.v1.routes.demo.pdf_search.router import router as pdf_search_router

router = APIRouter()
router.include_router(
    pdf_search_router,
    prefix="/pdf-search",
    tags=["Demo: PDF Search"],
)
