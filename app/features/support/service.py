from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.features.customers.models import User
from app.features.support.models import Ticket, TicketMessage

ALLOWED_TRANSITIONS = {
    "open": {"in_progress", "closed"},
    "in_progress": {"waiting_customer", "resolved", "open"},
    "waiting_customer": {"in_progress", "closed"},
    "resolved": {"closed", "in_progress"},
    "closed": set(),
}


class TicketNotFoundError(Exception):
    pass


class TicketConflictError(Exception):
    pass


class TicketForbiddenError(Exception):
    pass


async def create_ticket(
    session: AsyncSession,
    customer_id: UUID,
    *,
    subject: str,
    description: str,
    priority: str,
) -> Ticket:
    ticket = Ticket(
        ticket_number=f"TKT-{uuid4().hex[:12].upper()}",
        customer_id=customer_id,
        subject=subject,
        description=description,
        priority=priority,
        status="open",
    )
    session.add(ticket)
    await session.commit()
    return await get_ticket(session, ticket.id)


async def get_ticket(
    session: AsyncSession,
    ticket_id: UUID,
    *,
    customer_id: UUID | None = None,
) -> Ticket:
    statement = (
        select(Ticket)
        .options(selectinload(Ticket.messages))
        .where(Ticket.id == ticket_id)
        .execution_options(populate_existing=True)
    )
    if customer_id is not None:
        statement = statement.where(Ticket.customer_id == customer_id)
    result = await session.execute(statement)
    ticket = result.scalar_one_or_none()
    if ticket is None:
        raise TicketNotFoundError
    return ticket


async def list_tickets(
    session: AsyncSession,
    *,
    customer_id: UUID | None = None,
    status: str | None = None,
    offset: int = 0,
    limit: int = 20,
) -> list[Ticket]:
    statement = (
        select(Ticket)
        .options(selectinload(Ticket.messages))
        .execution_options(populate_existing=True)
    )
    if customer_id is not None:
        statement = statement.where(Ticket.customer_id == customer_id)
    if status is not None:
        statement = statement.where(Ticket.status == status)
    statement = statement.order_by(Ticket.created_at.desc()).offset(offset).limit(limit)
    result = await session.execute(statement)
    return list(result.scalars().all())


async def add_ticket_message(
    session: AsyncSession,
    ticket_id: UUID,
    sender_id: UUID,
    *,
    body: str,
    is_internal: bool,
    customer_id: UUID | None = None,
) -> Ticket:
    ticket = await get_ticket(session, ticket_id, customer_id=customer_id)
    if ticket.status == "closed":
        raise TicketConflictError("Closed tickets cannot receive messages")
    message = TicketMessage(
        ticket_id=ticket.id,
        sender_id=sender_id,
        body=body,
        is_internal=is_internal,
    )
    session.add(message)
    if not is_internal and ticket.status == "waiting_customer":
        ticket.status = "in_progress"
    await session.commit()
    return await get_ticket(session, ticket_id, customer_id=customer_id)


async def update_ticket_status(
    session: AsyncSession, ticket_id: UUID, new_status: str,
) -> Ticket:
    ticket = await get_ticket(session, ticket_id)
    if new_status not in ALLOWED_TRANSITIONS[ticket.status]:
        raise TicketConflictError(
            f"Ticket cannot transition from {ticket.status} to {new_status}"
        )
    ticket.status = new_status
    ticket.resolved_at = datetime.now(UTC) if new_status == "resolved" else None
    await session.commit()
    return await get_ticket(session, ticket_id)


async def assign_ticket(
    session: AsyncSession, ticket_id: UUID, agent_id: UUID,
) -> Ticket:
    ticket = await get_ticket(session, ticket_id)
    result = await session.execute(
        select(User).where(
            User.id == agent_id,
            User.account_type.in_({"agent", "admin"}),
            User.is_active.is_(True),
        )
    )
    if result.scalar_one_or_none() is None:
        raise TicketConflictError("Assigned user must be an active support agent or admin")
    ticket.assigned_agent_id = agent_id
    await session.commit()
    return await get_ticket(session, ticket_id)
