"""历史感知检索器使用的提示词。"""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

HISTORY_AWARE_REWRITE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "根据对话历史，将用户当前问题改写为可独立理解的检索问题。"
            "只返回改写后的问题，不要回答。",
        ),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ]
)
