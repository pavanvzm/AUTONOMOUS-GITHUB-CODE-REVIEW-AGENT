"""Configuration management using Pydantic Settings."""

import os
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # GitHub App Authentication
    github_app_id: str
    github_private_key_path: str
    github_installation_id: str

    # Webhook Security
    github_webhook_secret: str

    # LLM API Keys (optional, at least one should be provided)
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None
    google_api_key: str | None = None

    # Application Settings
    default_llm_provider: Literal["anthropic", "openai", "google"] = "anthropic"
    log_level: str = "INFO"
    host: str = "0.0.0.0"
    port: int = 8000

    # MCP Server Settings
    mcp_host: str = "localhost"
    mcp_port: int = 8001

    @property
    def github_private_key(self) -> str:
        """Read the GitHub App private key from the file system."""
        try:
            with open(self.github_private_key_path, "r") as f:
                return f.read()
        except FileNotFoundError:
            raise ValueError(
                f"GitHub private key file not found at {self.github_private_key_path}"
            )

    def validate_llm_keys(self) -> None:
        """Validate that at least one LLM API key is provided."""
        if not any([self.anthropic_api_key, self.openai_api_key, self.google_api_key]):
            raise ValueError(
                "At least one LLM API key must be provided (ANTHROPIC_API_KEY, OPENAI_API_KEY, or GOOGLE_API_KEY)"
            )

    def get_enabled_llm_providers(self) -> list[str]:
        """Return a list of enabled LLM providers based on available API keys."""
        providers = []
        if self.anthropic_api_key:
            providers.append("anthropic")
        if self.openai_api_key:
            providers.append("openai")
        if self.google_api_key:
            providers.append("google")
        return providers


# Global settings instance
settings = Settings()
