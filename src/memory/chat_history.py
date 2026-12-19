"""会话聊天历史的存取与 Runnable 包装。"""

from threading import RLock

from langchain_core.chat_history import BaseChatMessageHistory, InMemoryChatMessageHistory
from langchain_core.runnables import Runnable
from langchain_core.runnables.history import RunnableWithMessageHistory


class InMemoryChatHistoryStore:
    """按会话 ID 管理进程内聊天历史，并提供历史感知 Runnable 包装。"""

    def __init__(self) -> None:
        self._histories: dict[str, BaseChatMessageHistory] = {}
        self._lock = RLock()

    def get_session_history(self, session_id: str) -> BaseChatMessageHistory:
        """获取指定会话的历史；首次访问时创建空历史。"""
        with self._lock:
            if session_id not in self._histories:
                self._histories[session_id] = InMemoryChatMessageHistory()
            return self._histories[session_id]

    def wrap(
        self,
        runnable: Runnable,
        *,
        input_messages_key: str = "input",
        history_messages_key: str = "chat_history",
        output_messages_key: str | None = "answer",
    ) -> RunnableWithMessageHistory:
        """用本存储提供的会话历史包装 Runnable。

        调用包装后的 Runnable 时，需通过 ``configurable.session_id`` 指定会话。
        ``output_messages_key`` 应与 Runnable 输出中的回答字段一致。
        """
        return RunnableWithMessageHistory(
            runnable,
            self.get_session_history,
            input_messages_key=input_messages_key,
            history_messages_key=history_messages_key,
            output_messages_key=output_messages_key,
        )
