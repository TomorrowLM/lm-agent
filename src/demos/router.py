"""Demo API 路由聚合。"""

from fastapi import APIRouter

from demos.pdf_search.router import router as pdf_search_router

router = APIRouter()
router.include_router(pdf_search_router, prefix="/pdf-search", tags=["Demo: PDF Search"])
