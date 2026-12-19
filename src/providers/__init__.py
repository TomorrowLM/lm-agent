"""外部模型 SDK 适配器。"""

from providers.chat_models import MultiModelChat, create_chat_model
from providers.embeddings import create_embeddings

__all__ = ["create_embeddings", "MultiModelChat", "create_chat_model"]
