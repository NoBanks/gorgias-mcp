"""Tool: send_ticket_reply - Send outward-facing reply to customer (gated)."""

import os
from typing import Any

from mcp.server.fastmcp import FastMCP

from ..client import GorgiasClient
from ..schemas import SendTicketReplyInput

ALLOW_OUTBOUND_ENV = "GORGIAS_ALLOW_OUTBOUND_REPLIES"
GATE_ERROR_MESSAGE = (
    "send_ticket_reply is disabled. "
    "Set GORGIAS_ALLOW_OUTBOUND_REPLIES=true to enable. "
    "Use draft_internal_note for safe path."
)


def register_send_ticket_reply(mcp: FastMCP) -> None:
    """Register the send_ticket_reply tool."""

    @mcp.tool(
        name="send_ticket_reply",
        description=(
            "Send an outward-facing reply directly to the customer. "
            "GATED by GORGIAS_ALLOW_OUTBOUND_REPLIES env var. "
            "Returns an error if the env var is not set to 'true'. "
            "Use draft_internal_note for the safe path."
        ),
        input_schema=SendTicketReplyInput.model_json_schema(),
    )
    def send_ticket_reply(
        ticket_id: int,
        body_text: str,
        sender_id: int,
        channel: str = "email",
    ) -> dict[str, Any]:
        """
        Send an outward-facing reply to a ticket.

        Args:
            ticket_id: The Gorgias ticket ID.
            body_text: The reply content visible to customer.
            sender_id: The Gorgias user ID acting as the sender.
            channel: The channel type ('email' or 'chat'). Defaults to 'email'.

        Returns:
            The created message data or an error dict.
        """
        allow_outbound = os.environ.get(ALLOW_OUTBOUND_ENV, "").strip().lower()
        if allow_outbound != "true":
            return {"error": GATE_ERROR_MESSAGE}

        client = GorgiasClient()

        payload = {
            "source": {"type": channel},
            "sender": {"id": sender_id},
            "body_text": body_text,
        }

        result = client.post(
            endpoint=f"/tickets/{ticket_id}/messages",
            json=payload,
        )

        return result
