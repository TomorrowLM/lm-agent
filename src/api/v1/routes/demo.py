"""PDF Search HTTP API 路由。"""

from fastapi import APIRouter

router = APIRouter()

@router.post("/pdf-search/chat")
def pdf_search_chat():
    return {"message": "PDF Search 接口已连通"}
