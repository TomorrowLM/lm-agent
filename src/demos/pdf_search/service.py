
# # 导入FAISS向量存储，用于存储和检索文档嵌入
# from langchain_community.vectorstores import FAISS
# # 使用项目统一的聊天模型和文本嵌入配置
# from providers import GLMEmbeddings, create_chat_model
# # 导入Document类，用于封装文档内容和元数据
# from langchain_core.documents import Document
# # 导入对话检索链，用于处理对话和检索
# from langchain_classic.chains import ConversationalRetrievalChain
from pathlib import Path
from knowledge.loader import load_pdf
from knowledge.vector.faiss import create_faiss
from knowledge.text.get_text_chunks import get_text_chunks
from providers.chat_models import create_chat_model
from knowledge.retriever.rag_chain import create_history_aware_rag_chain

def main() -> None:
    # 从当前文件位置定位示例 PDF，不依赖 Code Runner 的工作目录。
    pdf_path = Path(__file__).resolve().parents[2] / "assets" / "chatgpt.pdf"
    documents = load_pdf(needDocument=True, file_path=str(pdf_path))
    chunks = get_text_chunks(documents)
    vercel_embeddings = create_faiss(chunks)
    llm = create_chat_model()
    retreiver = vercel_embeddings.as_retriever()
    rag_chain = create_history_aware_rag_chain(
        llm=llm,
        retriever=retreiver,
        answer_prompt=None,  # Replace with actual answer prompt if available
        rewrite_prompt=None   # Replace with actual rewrite prompt if available
    )
    # results = vercel_embeddings.similarity_search("什么是ChatGPT？", k=3)
    # for result in results:
    #     print(result.metadata["source"])
    #     print(result.page_content)
    #     print("=" * 50)
    # llm = create_chat_model()
    


if __name__ == "__main__":
    main()