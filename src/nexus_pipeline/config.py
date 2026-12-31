"""Application settings."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str | None = None
    nexus_chat_model: str = "gpt-4o-mini"
    nexus_embedding_model: str = "text-embedding-3-small"
    nexus_vector_dir: Path = Path(".nexus/chroma")
    nexus_kb_dir: Path = Path("knowledge")
    nexus_top_k: int = 5
    nexus_max_log_chars: int = 30_000

    @property
    def use_llm(self) -> bool:
        return bool(self.openai_api_key and self.openai_api_key.strip())


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
