"""
Code Review Agent — Configuration via pydantic-settings.

All settings are loaded from environment variables or .env file.
"""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Deepseek LLM ---
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    deepseek_model: str = "deepseek-chat"

    # --- GitHub ---
    github_token: str = ""

    # --- RAG ---
    embedding_model: str = "all-MiniLM-L6-v2"
    chroma_persist_dir: str = "./data/chroma"
    knowledge_dir: str = "./knowledge/best_practices"

    # --- LangFuse ---
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    # --- Logging ---
    log_level: str = "INFO"
    log_format: str = "json"  # "json" or "console"

    # --- API Server ---
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    @property
    def chroma_persist_path(self) -> Path:
        return Path(self.chroma_persist_dir)


# Global settings instance
_settings: Settings | None = None


def get_settings() -> Settings:
    """Return the global settings instance (lazy init)."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
