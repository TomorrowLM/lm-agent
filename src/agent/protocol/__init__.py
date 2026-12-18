"""Agent 与聊天流共用的事件协议和标识符。"""

from agent.protocol.events import ErrorCode, EventType
from agent.protocol.ids import (
    new_block_id,
    new_client_request_id,
    new_conversation_id,
    new_message_id,
    new_run_id,
)

__all__ = [
    "ErrorCode",
    "EventType",
    "new_block_id",
    "new_client_request_id",
    "new_conversation_id",
    "new_message_id",
    "new_run_id",
]
