from functools import lru_cache
from typing import Self

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_ENV: str = "development"
    APP_NAME: str = "AI-Powered Customer Support & Resolution Platform"
    DEBUG: bool = False

    DATABASE_URL: str
    TEST_DATABASE_URL: str | None = None

    SECRET_KEY: SecretStr
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
    )

    @field_validator("APP_ENV")
    @classmethod
    def validate_app_env(cls, value: str) -> str:
        value = value.lower()

        if value not in {"development", "testing", "staging", "production"}:
            raise ValueError("Unsupported APP_ENV")

        return value

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        if not value.startswith("postgresql+asyncpg://"):
            raise ValueError("DATABASE_URL must use postgresql+asyncpg")

        return value

    @field_validator("TEST_DATABASE_URL")
    @classmethod
    def validate_test_database_url(cls, value: str | None) -> str | None:
        if value and not value.startswith("postgresql+asyncpg://"):
            raise ValueError("TEST_DATABASE_URL must use postgresql+asyncpg")

        return value

    @field_validator("ACCESS_TOKEN_EXPIRE_MINUTES")
    @classmethod
    def validate_token_expiry(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Token expiry must be greater than zero")

        return value

    @model_validator(mode="after")
    def validate_production_settings(self) -> Self:
        if self.APP_ENV == "production":
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production")

            if len(self.SECRET_KEY.get_secret_value()) < 32:
                raise ValueError("Production SECRET_KEY must contain at least 32 characters")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()