"""Application configuration loaded from environment variables and .env files."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for providers, timeouts, and kernel defaults."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Provider API keys (leave empty to skip that provider)
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    deepseek_api_key: str = ""
    groq_api_key: str = ""
    openrouter_api_key: str = ""

    # Base URLs
    openai_base_url: str = "https://api.openai.com/v1"
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    anthropic_base_url: str = "https://api.anthropic.com"
    gemini_base_url: str = "https://generativelanguage.googleapis.com"
    ollama_base_url: str = ""

    # Operational settings
    models_catalog_path: str = "models.json"
    request_timeout_seconds: float = 15.0
    ollama_timeout_seconds: float = 60.0
    use_mock_when_unconfigured: bool = True
    app_env: str = "development"
    log_level: str = "INFO"

    # SaaS settings (Auth, Rate Limiting, CORS & SQLite Metering)
    auth_enabled: bool = False
    admin_api_key: str = ""
    database_path: str = "data/saas.db"
    cors_origins: str = "*"
    expose_docs: bool | None = None

    def parsed_cors_origins(self) -> list[str]:
        """Split comma-separated CORS_ORIGINS into a clean list."""
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["*"]
