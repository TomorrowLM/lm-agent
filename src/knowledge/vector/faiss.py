from langchain_community.vectorstores import FAISS
from  providers import create_embeddings, create_chat_model 

def create_faiss(documents, embeddings=None):
    """
    创建FAISS索引并返回FAISS对象。
    
    参数:
        documents (list[Document]): 文档对象列表。
        embeddings: 文本嵌入模型。
    返回:
        FAISS: 创建的FAISS索引对象。    
    """
    # FAISS.from_documents 会生成文档向量并建立相似度索引。
    embeddings = embeddings or create_embeddings()
    vector_store = FAISS.from_documents(documents, embeddings)
    return vector_store