"""构建历史感知检索器和完整 RAG 问答链。"""

from langchain_classic.chains import (
    create_history_aware_retriever as _create_history_aware_retriever,
    create_retrieval_chain,
)
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import BasePromptTemplate
from langchain_core.runnables import Runnable

from prompts import HISTORY_AWARE_REWRITE_PROMPT


def create_history_aware_retriever(
    llm: Runnable,
    retriever: Runnable,
    prompt: BasePromptTemplate | None = None,
) -> Runnable:
    """创建历史感知检索器。

    返回的 Runnable 接收 ``input`` 和可选的 ``chat_history``。有历史时，
    先用 ``llm`` 改写检索问题；无历史时，直接把原问题交给 ``retriever``。
    本函数不保存或读取会话历史，历史由调用方传入。

    自定义 ``prompt`` 需要使用 ``input`` 和 ``chat_history`` 变量。
    """
    rewrite_prompt = prompt if prompt is not None else HISTORY_AWARE_REWRITE_PROMPT
    return _create_history_aware_retriever(llm, retriever, rewrite_prompt)


def create_history_aware_rag_chain(
    llm: Runnable,
    retriever: Runnable,
    answer_prompt: BasePromptTemplate,
    rewrite_prompt: BasePromptTemplate | None = None,
) -> Runnable:
    """创建包含历史改写、文档回答的完整检索问答链。

    输入包含 ``input`` 和可选的 ``chat_history``。完整链先按需改写问题
    并检索文档，再结合检索结果、当前问题和历史生成回答。回答提示词须包含
    ``context`` 变量；会话历史仍由调用方提供。
    """
    history_retriever = create_history_aware_retriever(
        llm,
        retriever,
        rewrite_prompt,
    )
    answer_chain = create_stuff_documents_chain(llm, answer_prompt)
    return create_retrieval_chain(history_retriever, answer_chain)
