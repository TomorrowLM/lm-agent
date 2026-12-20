"""PDF Search API 的请求与响应模型。"""

from pydantic import BaseModel, Field


class PdfSearchChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="当前问题")
    conversation_id: str | None = Field(
        default=None,
        description="会话 ID；首次请求可不传，后续追问复用响应中的 ID",
    )


class PdfSearchChatResponse(BaseModel):
    reply: str = Field(..., description="检索增强生成的回答")
    conversation_id: str = Field(..., description="本次对话使用的会话 ID")
    sources: list[str] = Field(default_factory=list, description="回答使用的来源")
