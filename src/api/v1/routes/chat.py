"""对话接口"""

from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse

from agent.service import AgentService
from agent.streaming import stream_chat_events
from api.v1.schemas.chat import ChatRequest, ChatResponse
from core.dependencies import get_agent_service

router = APIRouter()


@router.post("", response_model=ChatResponse)
async def chat(
    req: ChatRequest,
    agent_service: AgentService = Depends(get_agent_service),
) -> ChatResponse:
    reply = await agent_service.chat(req.message, req.model)
    return ChatResponse(reply=reply, model=req.model)


@router.post(
    "/stream",
    response_class=EventSourceResponse,
    responses={
        200: {
            "description": "SSE 聊天事件流",
            "content": {
                "text/event-stream": {
                    "schema": {"type": "string"},
                    "example": (
                        "event: STREAM_CREATED\n"
                        'data: {"eventType":"STREAM_CREATED","seq":1}\n\n'
                        "event: MESSAGE_STARTED\n"
                        'data: {"eventType":"MESSAGE_STARTED","seq":2}\n\n'
                    ),
                }
            },
        }
    },
)
async def chat_stream(
    req: ChatRequest,
    agent_service: AgentService = Depends(get_agent_service),
) -> EventSourceResponse:
    # 使用 LF 换行，与前端/测试解析器的 "\n\n" 事件分隔约定保持一致
    # EventSourceResponse 是 sse-starlette 提供的 SSE（Server-Sent Events）流式响应类。
    # 它会持续读取迭代器产生的数据，并通过 HTTP text/event-stream 响应逐条发送给客户端。
    return EventSourceResponse(
        stream_chat_events(
            agent_service=agent_service,
            message=req.message,
            model=req.model,
            conversation_id=req.conversation_id,
            client_request_id=req.client_request_id,
        ),
        sep="\n",
    )
