"""LLM 工厂：按优先级 DeepSeek → GLM → OpenAI 尝试，每次 invoke 独立重试。"""

import warnings
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatResult
from langchain_openai import ChatOpenAI

from core.config import settings


class MultiModelChat(BaseChatModel):
    """多提供方 LLM 包装器。

    每次 invoke 从 DeepSeek 开始独立重试，失败后依次降级到 GLM、OpenAI。
    """

    def __init__(
        self,
        temperature: float = 0,
        **kwargs: Any,
    ) -> None:
        super().__init__()
        self._temperature = temperature
        self._extra_kwargs = kwargs

    def _llm_type(self) -> str:
        return "multi-model-chat"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        for name, api_key, base_url, model in self._providers():
            if not api_key:
                warnings.warn(f"{name} 未配置 API Key，跳过。")
                continue
            try:
                client = ChatOpenAI(
                    api_key=api_key,
                    base_url=base_url,
                    model=model,
                    temperature=self._temperature,
                    **self._extra_kwargs,
                )
                return client._generate(messages, stop=stop, **kwargs)
            except Exception as e:
                warnings.warn(f"{name} 调用失败: {e}，尝试下一提供方。")
                continue
        raise RuntimeError("所有 LLM 提供方均不可用，请检查 .env 配置。")

    @staticmethod
    def _providers() -> list[tuple[str, str | None, str | None, str]]:
        return [
            ("DeepSeek", settings.deepseek_api_key, settings.deepseek_base_url, "deepseek-chat"),
            ("GLM", settings.glm_api_key, settings.glm_base_url, "glm-4-flash"),
            ("OpenAI", settings.openai_api_key, settings.openai_base_url, "gpt-3.5-turbo"),
        ]


def create_chat_model(temperature: float = 0, **kwargs: Any) -> MultiModelChat:
    """创建多提供方 LLM 实例，按 DeepSeek → GLM → OpenAI 优先级尝试。"""
    return MultiModelChat(temperature=temperature, **kwargs)