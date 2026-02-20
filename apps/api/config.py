from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


def _api_root() -> Path:
    """apps/api directory (where .env lives)."""
    return Path(__file__).resolve().parent


def _repo_root() -> Path:
    """Repo root: parent of apps, i.e. seller-ops-copilot. Resolved to absolute."""
    return (_api_root().parent.parent).resolve()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str((_api_root() / ".env").resolve()),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_api_key: str = ""
    azure_openai_deployment_chat: str = ""
    azure_openai_deployment_embed: str = ""

    chroma_persist_dir: str = ""
    chroma_collection_name: str = "kb_chunks"

    data_seed_dir: str = ""
    data_kb_dir: str = ""

    embeddings_provider: Literal["openai", "local", "keyword"] = "openai"

    llm_provider: Literal["openai", "ollama", "mock"] = "mock"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1"

    @property
    def chroma_path(self) -> Path:
        """Chroma persistence path: always under apps/api when not overridden (file-based, not cwd)."""
        if self.chroma_persist_dir:
            return Path(self.chroma_persist_dir).resolve()
        return (_api_root() / ".chroma").resolve()

    @property
    def seed_dir(self) -> Path:
        if self.data_seed_dir:
            return Path(self.data_seed_dir).resolve()
        return (_repo_root() / "data" / "seed").resolve()

    @property
    def kb_dir(self) -> Path:
        if self.data_kb_dir:
            return Path(self.data_kb_dir).resolve()
        return (_repo_root() / "data" / "kb").resolve()


settings = Settings()
