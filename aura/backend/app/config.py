import os
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "production"]

def _environment_file() -> str:
    env = os.getenv("AURA_ENV", "development").strip().lower()
    if env not in {"development", "production"}:
        raise ValueError("AURA_ENV must be 'development' or 'production'.")
    return f".env.{env}"

class Settings(BaseSettings):
    app_env: Environment = "development"
    llm_provider: str = "ollama"
    llm_model: str = "qwen2.5:3b"
    llm_api_key: SecretStr | None = None
    llm_base_url: str = "http://127.0.0.1:11434"
    llm_timeout_seconds: float = Field(default=45.0, gt=0, le=180)
    llm_temperature: float = Field(default=0.0, ge=0, le=2)
    llm_max_tokens: int = Field(default=512, ge=64, le=4096)
    llm_retries: int = Field(default=1, ge=0, le=3)
    llm_fallback_enabled: bool = True

    model_config = SettingsConfigDict(
        env_prefix="AURA_",
        env_file=_environment_file(),
        env_file_encoding="utf-8",
        extra="ignore",
    )

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
