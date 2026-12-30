from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.db.session import get_db
from app.features.customers.dependencies import get_current_customer
from app.features.support import router as support_router
from app.features.support.dependencies import get_current_agent


@pytest.fixture
async def support_client():
    from httpx import ASGITransport, AsyncClient

    from app.main import app

    customer_id = uuid4()
    agent_id = uuid4()

    async def override_db():
        yield object()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_customer] = lambda: SimpleNamespace(id=customer_id)
    app.dependency_overrides[get_current_agent] = lambda: SimpleNamespace(id=agent_id)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


def ticket_payload(customer_id=None):
    now = datetime.now(UTC)
    return {
        "id": str(uuid4()),
        "ticket_number": "TKT-123456789ABC",
        "customer_id": str(customer_id or uuid4()),
        "assigned_agent_id": None,
        "subject": "Order delivery issue",
        "description": "My order has not arrived yet.",
        "status": "open",
        "priority": "normal",
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
        "resolved_at": None,
        "messages": [],
    }


@pytest.mark.asyncio
async def test_customer_can_create_ticket(support_client, monkeypatch):
    from app.features.support.schemas import TicketRead

    payload = ticket_payload()

    async def create(_session, _customer_id, **_kwargs):
        return TicketRead.model_validate(payload)

    monkeypatch.setattr(support_router, "create_ticket", create)
    response = await support_client.post(
        "/api/v1/tickets",
        json={
            "subject": "Order delivery issue",
            "description": "My order has not arrived yet.",
        },
    )
    assert response.status_code == 201
    assert response.json()["status"] == "open"


@pytest.mark.asyncio
async def test_customer_ticket_response_hides_internal_messages(support_client, monkeypatch):
    from app.features.support.schemas import TicketRead

    payload = ticket_payload()
    payload["messages"] = [
        {
            "id": str(uuid4()),
            "sender_id": str(uuid4()),
            "body": "Customer-visible update",
            "is_internal": False,
            "created_at": datetime.now(UTC).isoformat(),
        },
        {
            "id": str(uuid4()),
            "sender_id": str(uuid4()),
            "body": "Private agent note",
            "is_internal": True,
            "created_at": datetime.now(UTC).isoformat(),
        },
    ]

    async def get_ticket(_session, _ticket_id, *, customer_id=None):
        return TicketRead.model_validate(payload)

    monkeypatch.setattr(support_router, "get_ticket", get_ticket)
    response = await support_client.get(f"/api/v1/tickets/{payload['id']}")
    assert response.status_code == 200
    assert len(response.json()["messages"]) == 1
    assert response.json()["messages"][0]["body"] == "Customer-visible update"


@pytest.mark.asyncio
async def test_agent_can_change_ticket_status(support_client, monkeypatch):
    from app.features.support.schemas import TicketRead

    payload = ticket_payload()
    payload["status"] = "in_progress"

    async def update_status(_session, _ticket_id, _status):
        return TicketRead.model_validate(payload)

    monkeypatch.setattr(support_router, "update_ticket_status", update_status)
    response = await support_client.patch(
        f"/api/v1/agent/tickets/{payload['id']}/status",
        json={"status": "in_progress"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


@pytest.mark.asyncio
async def test_invalid_ticket_transition_returns_conflict(support_client, monkeypatch):
    from app.features.support.service import TicketConflictError

    async def update_status(_session, _ticket_id, _status):
        raise TicketConflictError("Ticket cannot transition")

    monkeypatch.setattr(support_router, "update_ticket_status", update_status)
    response = await support_client.patch(
        f"/api/v1/agent/tickets/{uuid4()}/status",
        json={"status": "closed"},
    )
    assert response.status_code == 409
