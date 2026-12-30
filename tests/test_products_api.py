from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.db.session import get_db
from app.features.products import router as product_router
from app.features.products.dependencies import get_current_admin
from app.features.products.service import DuplicateSKUError, ProductNotFoundError


def make_product():
    now = datetime.now(UTC)
    return SimpleNamespace(
        id=uuid4(),
        sku="SKU-001",
        name="Wireless Mouse",
        description="Test product",
        unit_price=Decimal("799.00"),
        currency="INR",
        is_active=True,
        created_at=now,
        updated_at=now,
    )


@pytest.fixture
async def product_client():
    from httpx import ASGITransport, AsyncClient

    from app.main import app

    async def override_db():
        yield object()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_admin] = lambda: SimpleNamespace(id=uuid4())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_public_product_list_returns_active_products(product_client, monkeypatch):
    async def list_items(_session, **_kwargs):
        return [make_product()]

    monkeypatch.setattr(product_router, "list_products", list_items)
    response = await product_client.get("/api/v1/products")

    assert response.status_code == 200
    assert response.json()[0]["sku"] == "SKU-001"
    assert response.json()[0]["unit_price"] == "799.00"


@pytest.mark.asyncio
async def test_public_product_detail_returns_product(product_client, monkeypatch):
    product = make_product()

    async def get_item(_session, _product_id):
        return product

    monkeypatch.setattr(product_router, "get_product", get_item)
    response = await product_client.get(f"/api/v1/products/{product.id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Wireless Mouse"


@pytest.mark.asyncio
async def test_product_detail_returns_404_when_missing(product_client, monkeypatch):
    async def get_item(_session, _product_id):
        raise ProductNotFoundError

    monkeypatch.setattr(product_router, "get_product", get_item)
    response = await product_client.get(f"/api/v1/products/{uuid4()}")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_admin_can_create_product(product_client, monkeypatch):
    product = make_product()

    async def create_item(_session, data):
        assert data.sku == "SKU-001"
        return product

    monkeypatch.setattr(product_router, "create_product", create_item)
    response = await product_client.post(
        "/api/v1/products",
        json={
            "sku": "SKU-001",
            "name": "Wireless Mouse",
            "description": "Test product",
            "unit_price": "799.00",
            "currency": "inr",
        },
    )

    assert response.status_code == 201
    assert response.json()["currency"] == "INR"


@pytest.mark.asyncio
async def test_product_create_rejects_negative_price(product_client):
    response = await product_client.post(
        "/api/v1/products",
        json={"sku": "SKU-002", "name": "Bad product", "unit_price": "-1.00"},
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_product_create_rejects_duplicate_sku(product_client, monkeypatch):
    async def create_item(_session, _data):
        raise DuplicateSKUError

    monkeypatch.setattr(product_router, "create_product", create_item)
    response = await product_client.post(
        "/api/v1/products",
        json={"sku": "SKU-001", "name": "Wireless Mouse", "unit_price": "799.00"},
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_admin_can_update_product(product_client, monkeypatch):
    product = make_product()

    async def update_item(_session, _product_id, data):
        product.name = data.name
        return product

    monkeypatch.setattr(product_router, "update_product", update_item)
    response = await product_client.patch(
        f"/api/v1/products/{product.id}", json={"name": "Updated Mouse"}
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Mouse"
