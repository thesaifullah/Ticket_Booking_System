"""Pydantic models: the shape and validation rules for ticket data."""
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

Priority = Literal["low", "medium", "high"]
Status = Literal["open", "in_progress", "done"]


class TicketCreate(BaseModel):
    """Request body for POST /tickets."""

    title: str = Field(..., max_length=200)
    description: str = Field(default="", max_length=2000)
    priority: Priority = "medium"

    @field_validator("title")
    @classmethod
    def title_not_blank(cls, value: str) -> str:
        """Reject empty or whitespace-only titles (-> HTTP 422)."""
        value = value.strip()
        if not value:
            raise ValueError("title must not be empty")
        return value


class TicketUpdate(BaseModel):
    """Request body for PATCH /tickets/{id}. Both fields are optional."""

    status: Optional[Status] = None
    priority: Optional[Priority] = None

    @model_validator(mode="after")
    def at_least_one_field(self) -> "TicketUpdate":
        """An update that changes nothing is a client error (-> HTTP 422)."""
        if self.status is None and self.priority is None:
            raise ValueError("provide at least one of: status, priority")
        return self


class Ticket(BaseModel):
    """A ticket as returned by the API."""

    id: int
    title: str
    description: str
    priority: Priority
    status: Status
    created_at: str
