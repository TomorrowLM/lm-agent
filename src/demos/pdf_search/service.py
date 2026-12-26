"""PDF Search 问答服务。"""

from pathlib import Path
from threading import Lock
from typing import Any


class PdfSearchService:
    """持有 PDF 索引和 RAG 对话链，供多次请求复用。"""

    def __init__(self, pdf_path: str | Path | None = None) -> None:
        # 将 PDF Search 可选依赖延迟到首次创建服务时导入。
        from knowledge.loader import load_pdf
        from knowledge.retriever.rag_chain import create_history_aware_rag_chain
        from knowledge.text.get_text_chunks import get_text_chunks
        from knowledge.vector.faiss import create_faiss
        from memory.chat_history import InMemoryChatHistoryStore
        from prompts import RAG_ANSWER_PROMPT
        from providers.chat_models import create_chat_model

        if pdf_path is None:
            pdf_path = Path(__file__).resolve().parents[2] / "assets" / "chatgpt.pdf"

        documents = load_pdf(needDocument=True, file_path=str(pdf_path))
        chunks = get_text_chunks(documents)
        vector_store = create_faiss(chunks)

        rag_chain = create_history_aware_rag_chain(
            llm=create_chat_model(),
            retriever=vector_store.as_retriever(),
            answer_prompt=RAG_ANSWER_PROMPT,
        )
        self._rag_chain = rag_chain
        self._conversation = InMemoryChatHistoryStore().wrap(rag_chain)

    def chat(
        self,
        message: str,
        conversation_id: str,
        history_messages: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        """处理一次追问；优先使用数据库传入的持久化历史。"""
        # 有数据库历史时直接传给 RAG 链，不读取内存会话。
        if history_messages:
            from langchain_core.messages import AIMessage, HumanMessage

            chat_history = []
            for item in history_messages:
                if item["role"] == "user":
                    chat_history.append(HumanMessage(content=item["content"]))
                elif item["role"] == "assistant":
                    chat_history.append(AIMessage(content=item["content"]))

            result = self._rag_chain.invoke(
                {"input": message, "chat_history": chat_history}
            )
        else:
            # 数据库暂无历史时使用内存包装器；路由仍会把本轮问答写入 SQL。
            # 后续请求读到这轮记录后，会进入上面的数据库历史分支。
            result = self._conversation.invoke(
                {"input": message},
                config={"configurable": {"session_id": conversation_id}},
            )
        sources = sorted(
            {
                str(document.metadata.get("source") or "未知来源")
                for document in result.get("context", [])
            }
        )
        return {"reply": result["answer"], "sources": sources}


_service: PdfSearchService | None = None
_service_lock = Lock()


def get_pdf_search_service() -> PdfSearchService:
    """首次调用时初始化服务，之后在当前进程内复用同一实例。"""
    global _service
    if _service is None:
        with _service_lock:
            if _service is None:
                _service = PdfSearchService()
    return _service
