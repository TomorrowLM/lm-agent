from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

def load_pdf(file_path: str, needDocument: bool = False) -> list[Document]:
    """
    加载PDF文件并返回Document对象列表。
    
    参数:
        needDocument (bool): 是否打印每页的内容和元数据。
        file_path (str): PDF文件的路径。
        
    返回:
        list[Document]: 包含PDF内容的Document对象列表。
    """
    # 使用PyPDFLoader加载PDF文件
    loader = PyPDFLoader(file_path)
    # 将 PDF 转换为按页组织的 Document 列表，由调用方决定如何展示或处理。
    documents = loader.load()
    if needDocument: 
      docs = []
      for page_number, document in enumerate(documents, start=1):
          text = document.page_content.strip()
          file_name = Path(file_path).name
          page_index = document.metadata.get("page", page_number - 1)
          docs.append(   
            Document(
              # 提取段落文本
              page_content=text,
              # 添加元数据
              metadata={
                  **document.metadata,
                  "source": f"{file_name} on page {page_index}",
              },
          ))
      print(f"\nload_pdf加载完成：共 {len(docs)} 页")
      return docs
    else:
      return documents