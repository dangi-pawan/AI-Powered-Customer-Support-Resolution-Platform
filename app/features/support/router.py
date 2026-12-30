from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.features.customers.dependencies import CurrentCustomer
from app.features.support.dependencies import CurrentAgent, DbSession
from app.features.support.schemas import (
    TicketAssignment,
    TicketCreate,
    TicketMessageCreate,
    TicketRead,
    TicketStatusUpdate,
)
from app.features.support.service import (
    TicketConflictError,
    TicketNotFoundError,
    add_ticket_message,
    assign_ticket,
    create_ticket,
    get_ticket,
    list_tickets,
    update_ticket_status,
)

router = APIRouter(prefix="/api/v1", tags=["Support Tickets"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=404, detail="Ticket not found")


def _conflict(exc: TicketConflictError) -> HTTPException:
    return HTTPException(status_code=409, detail=str(exc))


def _customer_view(ticket: TicketRead) -> TicketRead:
    ticket.messages = [message for message in ticket.messages if not message.is_internal]
    return ticket


@router.post(
    "/tickets", response_model=TicketRead, status_code=status.HTTP_201_CREATED,
)
async def open_ticket(
    data: TicketCreate, session: DbSession, customer: CurrentCustomer,
) -> TicketRead:
    ticket = await create_ticket(
        session, customer.id, subject=data.subject,
        description=data.description, priority=data.priority,
    )
    return _customer_view(TicketRead.model_validate(ticket))


@router.get("/tickets", response_model=list[TicketRead])
async def customer_tickets(
    session: DbSession,
    customer: CurrentCustomer,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[TicketRead]:
    tickets = await list_tickets(
        session, customer_id=customer.id, offset=offset, limit=limit,
    )
    return [_customer_view(TicketRead.model_validate(ticket)) for ticket in tickets]


@router.get("/tickets/{ticket_id}", response_model=TicketRead)
async def customer_ticket(
    ticket_id: UUID, session: DbSession, customer: CurrentCustomer,
) -> TicketRead:
    try:
        ticket = await get_ticket(session, ticket_id, customer_id=customer.id)
    except TicketNotFoundError:
        raise _not_found() from None
    return _customer_view(TicketRead.model_validate(ticket))


@router.post("/tickets/{ticket_id}/messages", response_model=TicketRead)
async def customer_reply(
    ticket_id: UUID, data: TicketMessageCreate,
    session: DbSession, customer: CurrentCustomer,
) -> TicketRead:
    try:
        ticket = await add_ticket_message(
            session, ticket_id, customer.id, body=data.body,
            is_internal=False, customer_id=customer.id,
        )
    except TicketNotFoundError:
        raise _not_found() from None
    except TicketConflictError as exc:
        raise _conflict(exc) from exc
    return _customer_view(TicketRead.model_validate(ticket))


@router.get("/agent/tickets", response_model=list[TicketRead])
async def agent_tickets(
    session: DbSession, _: CurrentAgent,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[TicketRead]:
    return [
        TicketRead.model_validate(ticket)
        for ticket in await list_tickets(
            session, status=status_filter, offset=offset, limit=limit,
        )
    ]


@router.patch("/agent/tickets/{ticket_id}/status", response_model=TicketRead)
async def agent_update_status(
    ticket_id: UUID, data: TicketStatusUpdate,
    session: DbSession, _: CurrentAgent,
) -> TicketRead:
    try:
        ticket = await update_ticket_status(session, ticket_id, data.status)
    except TicketNotFoundError:
        raise _not_found() from None
    except TicketConflictError as exc:
        raise _conflict(exc) from exc
    return TicketRead.model_validate(ticket)


@router.patch("/agent/tickets/{ticket_id}/assignment", response_model=TicketRead)
async def agent_assign_ticket(
    ticket_id: UUID, data: TicketAssignment,
    session: DbSession, _: CurrentAgent,
) -> TicketRead:
    try:
        ticket = await assign_ticket(session, ticket_id, data.agent_id)
    except TicketNotFoundError:
        raise _not_found() from None
    except TicketConflictError as exc:
        raise _conflict(exc) from exc
    return TicketRead.model_validate(ticket)


@router.post("/agent/tickets/{ticket_id}/messages", response_model=TicketRead)
async def agent_reply(
    ticket_id: UUID, data: TicketMessageCreate,
    session: DbSession, agent: CurrentAgent,
) -> TicketRead:
    try:
        ticket = await add_ticket_message(
            session, ticket_id, agent.id, body=data.body,
            is_internal=data.is_internal,
        )
    except TicketNotFoundError:
        raise _not_found() from None
    except TicketConflictError as exc:
        raise _conflict(exc) from exc
    return TicketRead.model_validate(ticket)
