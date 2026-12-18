from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(BASE_DIR / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "BHOJAN"
    APP_TAGLINE: str = "Intelligent Food. Smarter Living."
    ASSISTANT_NAME: str = "AMMU"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = (
        "postgresql+psycopg://bhojan:bhojan_dev_password@localhost:5433/bhojan"
    )

    JWT_SECRET_KEY: str = "change-this-to-a-long-random-secret-key-at-least-32-chars"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    LLM_PROVIDER: str = "none"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str = ""
    LLM_TIMEOUT_SECONDS: int = 20

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_postgres_only(cls, value: str) -> str:
        if value.strip().lower().startswith("sqlite"):
            raise ValueError("SQLite is not supported. BHOJAN requires PostgreSQL.")
        return value

    @property
    def cors_origins_list(self) -> List[str]:
        raw = self.CORS_ORIGINS.strip()
        if not raw:
            return ["http://localhost:5173"]
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    @property
    def ai_enabled(self) -> bool:
        return (
            self.LLM_PROVIDER.strip().lower() not in ("", "none", "disabled")
            and bool(self.LLM_API_KEY.strip())
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
