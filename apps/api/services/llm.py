"""LLM providers: openai, ollama, or mock (caller uses chat_service._mock_answer for mock)."""
from abc import ABC, abstractmethod
import json
import logging
import urllib.error
import urllib.request
from typing import Optional

log = logging.getLogger(__name__)


class LLMProvider(ABC):
    @abstractmethod
    def complete(self, messages: list[dict[str, str]]) -> str:
        """Return assistant text for the given messages (OpenAI message format)."""
        ...


class OpenAILLMProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self._client = __import__("openai").OpenAI(api_key=api_key)
        self._model = model

    def complete(self, messages: list[dict[str, str]]) -> str:
        resp = self._client.chat.completions.create(
            model=self._model,
            messages=messages,
        )
        return resp.choices[0].message.content or ""


class OllamaLLMProvider(LLMProvider):
    def __init__(self, base_url: str, model: str):
        self._base_url = base_url.rstrip("/")
        self._model = model

    def complete(self, messages: list[dict[str, str]]) -> str:
        body = {"model": self._model, "messages": messages}
        req = urllib.request.Request(
            f"{self._base_url}/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as e:
            log.warning("Ollama request failed: %s", e)
            raise
        msg = data.get("message") or {}
        return (msg.get("content") or "").strip()


def get_llm_provider() -> Optional[LLMProvider]:
    """Return the configured LLM provider, or None for mock (caller uses _mock_answer)."""
    from config import settings

    if settings.llm_provider == "mock":
        return None
    if settings.llm_provider == "openai":
        if settings.openai_api_key:
            return OpenAILLMProvider(api_key=settings.openai_api_key)
        return None  # no key -> treat as mock
    if settings.llm_provider == "ollama":
        return OllamaLLMProvider(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
        )
    return None
