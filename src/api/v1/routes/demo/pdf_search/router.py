"""PDF Search HTTP 路由。"""

from uuid import uuid4

from fastapi import APIRouter

from api.v1.routes.demo.pdf_search.schemas import (
    PdfSearchChatRequest,
    PdfSearchChatResponse,
)
from demos.pdf_search.service import get_pdf_search_service

router = APIRouter()


@router.post("/chat", response_model=PdfSearchChatResponse)
def chat_pdf_search(req: PdfSearchChatRequest) -> PdfSearchChatResponse:
    """基于 PDF 检索回答问题，并按会话 ID 延续聊天历史。"""
    conversation_id = req.conversation_id or str(uuid4())
    result = get_pdf_search_service().chat(
        message=req.message,
        conversation_id=conversation_id,
    )
    return PdfSearchChatResponse(
        reply=result["reply"],
        conversation_id=conversation_id,
        sources=result["sources"],
    )
