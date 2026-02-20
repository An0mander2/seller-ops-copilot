from abc import ABC, abstractmethod
import logging
from typing import Literal

EmbeddingProviderName = Literal["openai", "local", "keyword"]
log = logging.getLogger(__name__)


class LocalEmbeddingsUnavailableError(Exception):
    """Raised when EMBEDDINGS_PROVIDER=local but sentence_transformers is not installed."""


class EmbeddingsProvider(ABC):
    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one embedding vector per input text."""
        ...


class OpenAIEmbeddingsProvider(EmbeddingsProvider):
    def __init__(self, api_key: str, model: str = "text-embedding-3-small"):
        self._client = __import__("openai").OpenAI(api_key=api_key)
        self._model = model

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        resp = self._client.embeddings.create(input=texts, model=self._model)
        return [e.embedding for e in resp.data]


class LocalEmbeddingsProvider(EmbeddingsProvider):
    """Local embeddings via sentence-transformers (all-MiniLM-L6-v2)."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        try:
            from sentence_transformers import SentenceTransformer
        except ModuleNotFoundError as e:
            log.warning(
                "sentence_transformers not found; use keyword mode or run: "
                "scripts/run_api.ps1 (Windows) or scripts/run_api.sh (macOS/Linux) to install and run with correct venv."
            )
            raise LocalEmbeddingsUnavailableError(
                "sentence_transformers not installed in this Python. "
                "Run the API with scripts/run_api.ps1 or scripts/run_api.sh so the correct venv is used, "
                "or set EMBEDDINGS_PROVIDER=keyword to use keyword retrieval without embeddings."
            ) from e
        self._model = SentenceTransformer(model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return self._model.encode(texts, convert_to_numpy=True).tolist()


def get_embeddings_provider(provider_override: EmbeddingProviderName | None = None) -> EmbeddingsProvider:
    from config import settings

    provider: EmbeddingProviderName = provider_override or settings.embeddings_provider
    if provider == "keyword":
        raise ValueError("Keyword mode does not use an embeddings provider; use retrieval path instead.")
    if provider == "local":
        return LocalEmbeddingsProvider()
    if provider == "openai":
        if settings.openai_api_key:
            return OpenAIEmbeddingsProvider(api_key=settings.openai_api_key)
        raise ValueError("OPENAI_API_KEY required when EMBEDDINGS_PROVIDER=openai")
    raise ValueError(f"Unknown embeddings provider: {provider!r}")
