"""Agent 服务层 —— 封装 LLM 调用逻辑，后续可替换为 LangChain/CrewAI 等框架"""

from typing import AsyncIterator

from openai import AsyncOpenAI

from core.config import Settings, settings


class AgentService:
    """基础 Agent，后续可扩展为多 Agent 协作、RAG、工具调用等"""

    def __init__(self, config: Settings = settings) -> None:
        self.client = AsyncOpenAI(
            base_url=config.deepseek_base_url,
            api_key=config.deepseek_api_key,
        )

    async def close(self) -> None:
        """释放底层 HTTP 客户端资源。"""
        await self.client.close()

    async def chat(self, message: str, model: str = "deepseek-chat") -> str:
        """执行一次非流式模型调用。"""
        resp = await self.client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": message}],
        )
        return resp.choices[0].message.content or ""

    async def chat_stream(self, message: str, model: str = "deepseek-chat") -> AsyncIterator[str]:
        """流式对话"""
        stream = await self.client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": message}],
            stream=True,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                yield delta.content
