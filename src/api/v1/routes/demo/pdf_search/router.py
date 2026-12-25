"""PDF Search HTTP 路由 —— 会话管理、历史读取与持久化问答。"""

import asyncio

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from api.v1.routes.demo.pdf_search.schemas import (
    ConversationItem,
    ConversationListResponse,
    CreateConversationResponse,
    MessageItem,
    MessageListResponse,
    PdfSearchChatRequest,
    PdfSearchChatResponse,
)
from db.models import User
from db.repositories import conversations, messages
from db.session import get_db
from demos.pdf_search.service import get_pdf_search_service
from utils.identity.deps import get_anonymous_user

router = APIRouter()


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> ConversationListResponse:
    items = await conversations.list_for_user(db, user.id)
    return ConversationListResponse(
        conversations=[
            ConversationItem(
                id=item.id,
                title=item.title,
                created_at=item.created_at,
                updated_at=item.updated_at,
            )
            for item in items
        ]
    )


@router.post("/conversations", response_model=CreateConversationResponse)
async def create_conversation(
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> CreateConversationResponse:
    conversation = await conversations.create_for_user(db, user.id)
    await db.commit()
    await db.refresh(conversation)
    return CreateConversationResponse(id=conversation.id, title=conversation.title)


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=MessageListResponse,
)
async def get_messages(
    conversation_id: str,
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> MessageListResponse:
    conversation = await conversations.get_for_user(db, conversation_id, user.id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="会话不存在")

    items = await messages.list_for_conversation(db, conversation_id)
    return MessageListResponse(
        messages=[
            MessageItem(
                role=item.role,
                content=item.content,
                sources=item.sources.get("items") if item.sources else None,
                sequence=item.sequence,
                created_at=item.created_at,
            )
            for item in items
        ]
    )


@router.post("/chat", response_model=PdfSearchChatResponse)
async def chat_pdf_search(
    req: PdfSearchChatRequest,
    user: User = Depends(get_anonymous_user),
    db: AsyncSession = Depends(get_db),
) -> PdfSearchChatResponse:
    conversation_id = req.conversation_id
    if not conversation_id:
        conversation = await conversations.create_for_user(db, user.id)
        await db.commit()
        await db.refresh(conversation)
        conversation_id = conversation.id
    else:
        conversation = await conversations.get_for_user(db, conversation_id, user.id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="会话不存在")

    existing_messages = await messages.list_for_conversation(db, conversation_id)
    next_sequence = max((item.sequence for item in existing_messages), default=-1) + 1
    history_dicts = [
        {"role": item.role, "content": item.content}
        for item in existing_messages
    ]

    messages.add_message(
        db,
        conversation_id=conversation_id,
        role="user",
        content=req.message,
        sequence=next_sequence,
    )
    if next_sequence == 0:
        conversation.title = req.message[:50]
    conversation.updated_at = func.now()
    await db.commit()

    service = get_pdf_search_service()
    result = await asyncio.to_thread(
        service.chat, req.message, conversation_id, history_dicts
    )

    messages.add_message(
        db,
        conversation_id=conversation_id,
        role="assistant",
        content=result["reply"],
        sources={"items": result["sources"]},
        sequence=next_sequence + 1,
    )
    conversation.updated_at = func.now()
    await db.commit()

    return PdfSearchChatResponse(
        reply=result["reply"],
        conversation_id=conversation_id,
        sources=result["sources"],
    )
