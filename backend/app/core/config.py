"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Typed, environment-driven application settings."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "NEXUS AI"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    SECRET_KEY: str = "nexus-dev-only-secret-key-change-in-production-9f2c8b1a"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    ALGORITHM: str = "HS256"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'nexus_ai.db').as_posix()}"

    STORAGE_DIR: str = str(BACKEND_DIR / "storage")
    MAX_UPLOAD_SIZE_MB: int = 10

    RATE_LIMIT_AUTH_PER_MINUTE: int = 30
    RATE_LIMIT_AI_PER_MINUTE: int = 40

    # AI provider settings ("none", "openai", "gemini", "openai_compatible")
    AI_PROVIDER: str = "none"
    AI_API_KEY: str = ""
    AI_MODEL: str = "gpt-4o-mini"
    AI_BASE_URL: str = ""
    AI_TIMEOUT_SECONDS: int = 30

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, value: str, info) -> str:
        env = (info.data.get("APP_ENV") or "development").lower()
        if env == "production" and (
            len(value) < 32 or "change-this" in value or "nexus-dev-only" in value
        ):
            raise ValueError("SECRET_KEY must be a strong random value in production.")
        return value

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def storage_path(self) -> Path:
        path = Path(self.STORAGE_DIR)
        if not path.is_absolute():
            path = (BACKEND_DIR / path).resolve()
        return path

    @property
    def resumes_dir(self) -> Path:
        return self.storage_path / "resumes"

    @property
    def reports_dir(self) -> Path:
        return self.storage_path / "reports"

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def ai_configured(self) -> bool:
        return self.AI_PROVIDER.lower() in {"openai", "gemini", "openai_compatible"} and bool(
            self.AI_API_KEY.strip()
        )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.resumes_dir.mkdir(parents=True, exist_ok=True)
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    return settings
