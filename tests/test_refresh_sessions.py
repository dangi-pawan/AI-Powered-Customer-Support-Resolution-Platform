from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.features.customers import router as customer_router
from app.features.customers.dependencies import get_current_customer
from app.features.customers.service import (
    InvalidRefreshTokenError,
    RefreshTokenReuseError,
)


@pytest.mark.asyncio
async def test_refresh_rotates_tokens_and_returns_new_access_token(client, monkeypatch):
    customer = SimpleNamespace(id=uuid4())
    calls = []

    async def rotate(_session, token):
        calls.append(token)
        return customer, "replacement-refresh-token"

    monkeypatch.setattr(customer_router, "rotate_refresh_session", rotate)
    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "original-refresh-token"},
    )

    assert response.status_code == 200
    assert calls == ["original-refresh-token"]
    assert response.json()["refresh_token"] == "replacement-refresh-token"
    assert response.json()["access_token"]


@pytest.mark.asyncio
async def test_refresh_rejects_reused_token_family(client, monkeypatch):
    async def rotate(_session, _token):
        raise RefreshTokenReuseError

    monkeypatch.setattr(customer_router, "rotate_refresh_session", rotate)
    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "reused-token"},
    )

    assert response.status_code == 401
    assert "reuse detected" in response.json()["detail"]


@pytest.mark.asyncio
async def test_refresh_rejects_unknown_token(client, monkeypatch):
    async def rotate(_session, _token):
        raise InvalidRefreshTokenError

    monkeypatch.setattr(customer_router, "rotate_refresh_session", rotate)
    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "unknown-token"},
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_refresh_token(client, monkeypatch):
    revoked = []

    async def revoke(_session, token):
        revoked.append(token)

    monkeypatch.setattr(customer_router, "revoke_refresh_session", revoke)
    response = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": "token-to-revoke"},
    )

    assert response.status_code == 204
    assert revoked == ["token-to-revoke"]
