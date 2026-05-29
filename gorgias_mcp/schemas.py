"""Pydantic v2 schemas for Gorgias MCP server tools."""

from typing import Optional
from enum import Enum
from pydantic import BaseModel, Field


class ChannelType(str, Enum):
    """Supported channel types for ticket replies."""
    EMAIL = "email"
    CHAT = "chat"


class ListOpenTicketsInput(BaseModel):
    """Input schema for list_open_tickets tool."""
    limit: int = Field(
        default=30,
        ge=1,
        le=100,
        description="Maximum number of tickets to return"
    )


class GetTicketContextInput(BaseModel):
    """Input schema for get_ticket_context tool."""
    ticket_id: int = Field(
        description="The Gorgias ticket ID"
    )


class DraftInternalNoteInput(BaseModel):
    """Input schema for draft_internal_note tool."""
    ticket_id: int = Field(
        description="The Gorgias ticket ID"
    )
    body_text: str = Field(
        description="The internal note content (plain text)"
    )
    sender_id: int = Field(
        description="The Gorgias user ID acting as the note author"
    )


class SendTicketReplyInput(BaseModel):
    """Input schema for send_ticket_reply tool."""
    ticket_id: int = Field(
        description="The Gorgias ticket ID"
    )
    body_text: str = Field(
        description="The reply content visible to customer"
    )
    sender_id: int = Field(
        description="The Gorgias user ID sending the reply"
    )
    channel: ChannelType = Field(
        default=ChannelType.EMAIL,
        description="The channel type for the reply"
    )


class GetCustomerHistoryInput(BaseModel):
    """Input schema for get_customer_history tool."""
    email_address: str = Field(
        description="The customer's email"
    )
