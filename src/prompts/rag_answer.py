"""检索增强问答使用的回答提示词。"""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

RAG_ANSWER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "请根据检索到的资料回答用户问题。若资料中没有答案，请明确说明。\n\n"
            "检索到的资料：\n{context}",
        ),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ]
)
