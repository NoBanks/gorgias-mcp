"""Tool to draft internal notes on Gorgias tickets."""

from typing import Any

from mcp.server.fastmcp import FastMCP

from gorgias_mcp.client import GorgiasClient, GorgiasAPIError
from gorgias_mcp.schemas import DraftInternalNoteInput


def register_draft_internal_note(mcp: FastMCP, client: GorgiasClient) -> None:
    """Register the draft_internal_note tool with the MCP server."""

    @mcp.tool(
        name="draft_internal_note",
        description=(
            "Leave an invisible internal note on a ticket with AI context, "
            "suggested replies, or pre-computed customer data for human agents. "
            "NEVER visible to the customer. This is the SAFE agent action path."
        ),
        input_schema=DraftInternalNoteInput.model_json_schema(),
    )
    def draft_internal_note(
        ticket_id: int,
        body_text: str,
        sender_id: int,
    ) -> dict[str, Any]:
        """
        Draft an internal note on a Gorgias ticket.

        Args:
            ticket_id: The Gorgias ticket ID.
            body_text: The internal note content (plain text).
            sender_id: The Gorgias user ID acting as the note author.

        Returns:
            A dictionary containing the created note data or error.
        """
        payload = {
            "source": {"type": "internal-note"},
            "sender": {"id": sender_id},
            "body_text": body_text,
        }

        try:
            response = client.post(
                endpoint=f"/tickets/{ticket_id}/messages",
                json=payload,
            )
            return {"data": response.get("data", response)}
        except GorgiasAPIError as e:
            return {"error": str(e)}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}
