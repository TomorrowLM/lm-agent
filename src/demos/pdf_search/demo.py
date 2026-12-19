"""可直接运行的 PDF Search 会话问答示例。"""

from pathlib import Path

from knowledge.loader import load_pdf
from knowledge.retriever.rag_chain import create_history_aware_rag_chain
from knowledge.text.get_text_chunks import get_text_chunks
from knowledge.vector.faiss import create_faiss
from memory.chat_history import InMemoryChatHistoryStore
from prompts import RAG_ANSWER_PROMPT
from providers.chat_models import create_chat_model


def main() -> None:
    # 从项目内的示例 PDF 建立向量索引。
    pdf_path = Path(__file__).resolve().parents[2] / "assets" / "chatgpt.pdf"
    documents = load_pdf(needDocument=True, file_path=str(pdf_path))
    chunks = get_text_chunks(documents)
    vector_store = create_faiss(chunks)

    rag_chain = create_history_aware_rag_chain(
        llm=create_chat_model(),
        retriever=vector_store.as_retriever(),
        answer_prompt=RAG_ANSWER_PROMPT,
    )
    conversation = InMemoryChatHistoryStore().wrap(rag_chain)
    config = {"configurable": {"session_id": "demo"}}

    for question in ("ChatGPT 是什么？", "它有什么好处？"):
        result = conversation.invoke({"input": question}, config=config)
        print("回答：", result["answer"])
        print("检索文档数：", len(result["context"]))


if __name__ == "__main__":
    main()
