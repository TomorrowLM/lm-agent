# 导入递归字符文本分割器，用于将文档分割成小块
from langchain_text_splitters import RecursiveCharacterTextSplitter

# 将文档分割成小块文本
def get_text_chunks(docs, text_splitter_params=None):
    text_splitter_params = text_splitter_params or {"chunk_size": 512, "chunk_overlap": 100}
    # 创建文本分割器
    text_splitter = RecursiveCharacterTextSplitter(**text_splitter_params)
    # 分割文档
    docs_chunks = text_splitter.split_documents(docs)
    print(f"\nget_text_chunks分割完成：共 {len(docs_chunks)} 块")
    return docs_chunks
  