from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def reject_nul(value: str) -> str:
    if "\x00" in value:
        raise ValueError("Text must not contain NUL characters")
    return value


class TicketCreate(BaseModel):
    subject: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=10, max_length=10000)
    priority: str = "normal"

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("subject", "description")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return reject_nul(value)

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {"low", "normal", "high", "urgent"}:
            raise ValueError("Unsupported ticket priority")
        return normalized


class TicketMessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=10000)
    is_internal: bool = False

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("body")
    @classmethod
    def validate_body(cls, value: str) -> str:
        return reject_nul(value)


class TicketStatusUpdate(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {
            "open", "in_progress", "waiting_customer", "resolved", "closed"
        }:
            raise ValueError("Unsupported ticket status")
        return normalized


class TicketAssignment(BaseModel):
    agent_id: UUID


class TicketMessageRead(BaseModel):
    id: UUID
    sender_id: UUID
    body: str
    is_internal: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TicketRead(BaseModel):
    id: UUID
    ticket_number: str
    customer_id: UUID
    assigned_agent_id: UUID | None
    subject: str
    description: str
    status: str
    priority: str
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    messages: list[TicketMessageRead]

    model_config = ConfigDict(from_attributes=True)
