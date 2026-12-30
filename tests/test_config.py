import pytest
from pydantic import ValidationError

from app.core.config import Settings


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "APP_ENV": "testing",
        "DEBUG": False,
        "DATABASE_URL": "postgresql+asyncpg://user:pass@localhost:5432/app_db",
        "TEST_DATABASE_URL": "postgresql+asyncpg://user:pass@localhost:5432/test_db",
        "SECRET_KEY": "test-secret-key",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_settings_accept_separate_test_database() -> None:
    settings = make_settings()

    assert settings.APP_ENV == "testing"
    assert settings.DATABASE_URL != settings.TEST_DATABASE_URL


def test_settings_reject_same_database_for_tests() -> None:
    database_url = "postgresql+asyncpg://user:pass@localhost:5432/app_db"

    with pytest.raises(ValidationError, match="TEST_DATABASE_URL must be different"):
        make_settings(DATABASE_URL=database_url, TEST_DATABASE_URL=database_url)


def test_production_rejects_debug_mode() -> None:
    with pytest.raises(ValidationError, match="DEBUG must be false"):
        make_settings(
            APP_ENV="production",
            DEBUG=True,
            SECRET_KEY="a-production-secret-key-that-is-long-enough",
        )


def test_production_requires_long_secret() -> None:
    with pytest.raises(ValidationError, match="at least 32 characters"):
        make_settings(APP_ENV="production", SECRET_KEY="too-short-secret")
