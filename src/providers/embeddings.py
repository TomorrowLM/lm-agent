"""优先使用 GLM，首次调用不可用时使用 Hugging Face 生成文本向量。"""

import warnings
from langchain_core.embeddings import Embeddings
from openai import APIError, OpenAI
from core.config import settings
class create_embeddings(Embeddings):
	"""GLM 嵌入适配器；首次成功生成向量后固定模型，避免混用。"""

	def __init__(
		self,
		model: str = "embedding-2",
		fallback_model: str = "all-MiniLM-L6-v2",
	) -> None:
		self.model = model
		self.fallback_model = fallback_model
		self._fallback = None
		self._backend_locked = False
		api_key = settings.glm_api_key
		base_url = settings.glm_base_url
		self.client = OpenAI(api_key=api_key, base_url=base_url) if api_key and base_url else None
		if self.client is None:
			self._use_fallback("未配置 GLM_API_KEY 或 GLM_BASE_URL")

	def _use_fallback(self, reason: str) -> None:
		# 不同模型的向量不可混用；持久化集合应按模型分别建立。
		try:
			from langchain_huggingface import HuggingFaceEmbeddings
		except ImportError as exc:
			raise RuntimeError(
				"Hugging Face 回退需要可选依赖，请运行 `uv sync --extra embeddings-fallback`。"
			) from exc

		warnings.warn(
			f"{reason}，切换到 Hugging Face 模型 {self.fallback_model}；"
			"请使用该模型专属的向量集合，勿与其他模型的向量混用。",
			RuntimeWarning,
			stacklevel=2,
		)
		self._fallback = HuggingFaceEmbeddings(model_name=self.fallback_model)

	def embed_documents(self, texts: list[str]) -> list[list[float]]:
		if not texts:
			return []
		if self._fallback is not None:
			result = self._fallback.embed_documents(texts)
		else:
			try:
				# 整批成功后才固定后端；失败时整批重新生成，避免混用向量。
				result = [self._embed(text) for text in texts]
			except APIError:
				if self._backend_locked:
					raise
				self._use_fallback("GLM embedding 请求失败")
				result = self._fallback.embed_documents(texts)
		self._backend_locked = True
		return result

	def embed_query(self, text: str) -> list[float]:
		if self._fallback is not None:
			result = self._fallback.embed_query(text)
		else:
			try:
				result = self._embed(text)
			except APIError:
				if self._backend_locked:
					raise
				self._use_fallback("GLM embedding 请求失败")
				result = self._fallback.embed_query(text)
		self._backend_locked = True
		return result

	def _embed(self, text: str) -> list[float]:
		response = self.client.embeddings.create(input=text, model=self.model)
		return response.data[0].embedding
