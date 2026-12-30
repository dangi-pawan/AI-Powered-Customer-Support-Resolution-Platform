from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.db.session import get_db
from app.features.commerce import router as commerce_router
from app.features.customers.dependencies import get_current_customer


@pytest.fixture
async def commerce_client():
    from httpx import ASGITransport, AsyncClient

    from app.main import app

    async def override_db():
        yield object()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_customer] = lambda: SimpleNamespace(id=uuid4())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_customer_can_read_cart(commerce_client, monkeypatch):
    async def read_cart(_session, _customer_id):
        return {"items": [], "subtotal": "0.00", "currency": None}

    monkeypatch.setattr(commerce_router, "get_cart", read_cart)
    response = await commerce_client.get("/api/v1/cart")
    assert response.status_code == 200
    assert response.json()["items"] == []


@pytest.mark.asyncio
async def test_customer_can_add_cart_item(commerce_client, monkeypatch):
    product_id = uuid4()

    async def add_item(_session, _customer_id, _product_id, quantity):
        assert _product_id == product_id
        assert quantity == 2
        return {"items": [], "subtotal": "0.00", "currency": None}

    monkeypatch.setattr(commerce_router, "add_cart_item", add_item)
    response = await commerce_client.post(
        "/api/v1/cart/items", json={"product_id": str(product_id), "quantity": 2}
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_checkout_rejects_empty_cart(commerce_client, monkeypatch):
    from app.features.commerce.service import CommerceConflictError

    async def place_order(_session, _customer_id):
        raise CommerceConflictError("Cart is empty")

    monkeypatch.setattr(commerce_router, "checkout", place_order)
    response = await commerce_client.post("/api/v1/orders/checkout")
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_customer_order_is_not_found_for_other_owner(commerce_client, monkeypatch):
    from app.features.commerce.service import CommerceNotFoundError

    async def read_order(_session, _customer_id, _order_id):
        raise CommerceNotFoundError

    monkeypatch.setattr(commerce_router, "get_order", read_order)
    response = await commerce_client.get(f"/api/v1/orders/{uuid4()}")
    assert response.status_code == 404
