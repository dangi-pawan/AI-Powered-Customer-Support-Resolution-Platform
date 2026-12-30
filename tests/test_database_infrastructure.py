from app.db.base import Base
from app.db.session import AsyncSessionLocal, engine


def test_database_engine_uses_async_pool() -> None:
    assert engine.url.drivername == "postgresql+asyncpg"
    assert engine.pool is not None


def test_async_session_factory_is_configured() -> None:
    assert AsyncSessionLocal.kw["expire_on_commit"] is False
    assert AsyncSessionLocal.kw["autoflush"] is False


def test_base_has_metadata_naming_convention() -> None:
    assert Base.metadata.naming_convention is not None
    assert "pk" in Base.metadata.naming_convention
