"""Gorgias API client for the MCP server."""

import base64
import os
from typing import Any

import httpx

from .schemas import (
    DraftInternalNoteInput,
    GetCustomerHistoryInput,
    GetTicketContextInput,
    ListOpenTicketsInput,
    SendTicketReplyInput,
)


class GorgiasAPIError(Exception):
    """Raised when the Gorgias API returns an error."""

    def __init__(self, message: str, status_code: int | None = None):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class GorgiasClient:
    """Async client for the Gorgias REST API."""

    def __init__(self):
        self.domain = os.environ.get("GORGIAS_DOMAIN")
        self.email = os.environ.get("GORGIAS_EMAIL")
        self.api_key = os.environ.get("GORGIAS_API_KEY")
        self.allow_outbound_replies = os.environ.get("GORGIAS_ALLOW_OUTBOUND_REPLIES", "false")

        if not self.domain:
            raise ValueError("GORGIAS_DOMAIN environment variable is required")
        if not self.email:
            raise ValueError("GORGIAS_EMAIL environment variable is required")
        if not self.api_key:
            raise ValueError("GORGIAS_API_KEY environment variable is required")

        self.base_url = f"https://{self.domain}.gorgias.com/api"
        credentials = f"{self.email}:{self.api_key}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode()
        self.auth_header = f"Basic {encoded_credentials}"

    def _get_headers(self) -> dict[str, str]:
        """Return headers for API requests."""
        return {
            "Authorization": self.auth_header,
            "Content-Type": "application/json",
        }

    async def _request(self, method: str, url: str, **kwargs) -> dict[str, Any]:
        """Make an async HTTP request to the Gorgias API."""
        headers = self._get_headers()
        headers.update(kwargs.pop("headers", {}))

        async with httpx.AsyncClient() as client:
            response = await client.request(
                method=method,
                url=url,
                headers=headers,
                **kwargs,
            )

            if response.status_code == 429:
                raise GorgiasAPIError(
                    "rate limited, retry after delay per Gorgias plan tier",
                    status_code=429,
                )

            if response.status_code >= 400:
                raise GorgiasAPIError(
                    f"API error: {response.text}",
                    status_code=response.status_code,
                )

            return response.json()

    async def list_open_tickets(self, input_data: ListOpenTicketsInput) -> dict[str, Any]:
        """Retrieve unresolved support tickets."""
        limit = input_data.limit if input_data.limit is not None else 30
        url = f"{self.base_url}/tickets"
        params = {
            "status": "open",
            "limit": limit,
            "order_by": "updated_datetime:desc",
        }
        return await self._request("GET", url, params=params)

    async def get_ticket_context(self, input_data: GetTicketContextInput) -> dict[str, Any]:
        """Fetch the entire conversation history of a specific ticket."""
        ticket_id = input_data.ticket_id
        url = f"{self.base_url}/tickets/{ticket_id}/messages"
        return await self._request("GET", url)

    async def draft_internal_note(
        self, input_data: DraftInternalNoteInput
    ) -> dict[str, Any]:
        """Leave an invisible internal note on a ticket."""
        ticket_id = input_data.ticket_id
        url = f"{self.base_url}/tickets/{ticket_id}/messages"
        body = {
            "source": {"type": "internal-note"},
            "sender": {"id": input_data.sender_id},
            "body_text": input_data.body_text,
        }
        return await self._request("POST", url, json=body)

    async def send_ticket_reply(self, input_data: SendTicketReplyInput) -> dict[str, Any]:
        """Send an outward-facing reply to the customer."""
        if self.allow_outbound_replies != "true":
            return {
                "error": (
                    "send_ticket_reply is disabled. "
                    "Set GORGIAS_ALLOW_OUTBOUND_REPLIES=true to enable. "
                    "Use draft_internal_note for safe path."
                )
            }

        ticket_id = input_data.ticket_id
        url = f"{self.base_url}/tickets/{ticket_id}/messages"
        channel = input_data.channel if input_data.channel is not None else "email"
        body = {
            "source": {"type": channel},
            "sender": {"id": input_data.sender_id},
            "body_text": input_data.body_text,
        }
        return await self._request("POST", url, json=body)

    async def get_customer_history(
        self, input_data: GetCustomerHistoryInput
    ) -> dict[str, Any]:
        """Look up a customer profile by email."""
        url = f"{self.base_url}/customers"
        params = {"email": input_data.email_address}
        return await self._request("GET", url, params=params)
