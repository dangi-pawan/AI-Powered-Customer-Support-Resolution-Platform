from types import SimpleNamespace
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.db.session import get_db
from app.features.customers import router as customer_router
from app.features.customers.dependencies import get_current_customer
from app.features.customers.service import (
    EmailAlreadyRegisteredError,
    InactiveAccountError,
    InvalidCredentialsError,
)


@pytest.fixture
async def client():
    async def override_db():
        yield object()

    from app.main import app

    app.dependency_overrides[get_db] = override_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client
    app.dependency_overrides.clear()


def make_customer():
    profile = SimpleNamespace(
        id=uuid4(),
        first_name="Test",
        last_name="Customer",
        phone="9999999999",
    )
    return SimpleNamespace(
        id=uuid4(),
        email="customer@example.com",
        account_type="customer",
        is_active=True,
        email_verified_at=None,
        customer_profile=profile,
    )


@pytest.mark.asyncio
async def test_customer_registration_returns_created_customer(client, monkeypatch):
    customer = make_customer()

    async def register(_session, _data):
        return customer

    monkeypatch.setattr(customer_router, "register_customer", register)
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "customer@example.com",
            "password": "StrongPassword123!",
            "first_name": "Test",
            "last_name": "Customer",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "customer@example.com"
    assert response.json()["customer_profile"]["first_name"] == "Test"


@pytest.mark.asyncio
async def test_customer_registration_rejects_duplicate_email(client, monkeypatch):
    async def register(_session, _data):
        raise EmailAlreadyRegisteredError

    monkeypatch.setattr(customer_router, "register_customer", register)
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "customer@example.com",
            "password": "StrongPassword123!",
            "first_name": "Test",
            "last_name": "Customer",
        },
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_customer_login_returns_access_token(client, monkeypatch):
    async def authenticate(_session, _email, _password):
        return make_customer()

    async def issue_refresh(_session, _user_id):
        return "test-refresh-token", SimpleNamespace(id=uuid4())

    monkeypatch.setattr(customer_router, "authenticate_customer", authenticate)
    monkeypatch.setattr(customer_router, "issue_refresh_session", issue_refresh)
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "customer@example.com", "password": "StrongPassword123!"},
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]
    assert response.json()["refresh_token"]
    assert response.json()["expires_in"] > 0
    assert response.json()["refresh_expires_in"] > 0


@pytest.mark.asyncio
async def test_customer_login_rejects_invalid_credentials(client, monkeypatch):
    async def authenticate(_session, _email, _password):
        raise InvalidCredentialsError

    monkeypatch.setattr(customer_router, "authenticate_customer", authenticate)
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "customer@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_customer_login_rejects_inactive_account(client, monkeypatch):
    async def authenticate(_session, _email, _password):
        raise InactiveAccountError

    monkeypatch.setattr(customer_router, "authenticate_customer", authenticate)
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "customer@example.com", "password": "StrongPassword123!"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_customer_profile_requires_authentication(client):
    response = await client.get("/api/v1/customers/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_authenticated_customer_can_read_own_profile(client):
    customer = make_customer()

    from app.main import app

    app.dependency_overrides[get_current_customer] = lambda: customer
    response = await client.get("/api/v1/customers/me")

    assert response.status_code == 200
    assert response.json()["id"] == str(customer.id)
    assert response.json()["email"] == "customer@example.com"
