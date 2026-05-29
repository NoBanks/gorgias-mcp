"""Tool to fetch the entire conversation history of a specific ticket."""

from typing import Any

from mcp.types import Tool, TextContent

from gorgias_mcp.schemas import GetTicketContextInput
from gorgias_mcp.client import GorgiasClient, GorgiasAPIError


def get_ticket_context_tool() -> Tool:
    """Return the tool definition for get_ticket_context."""
    return Tool(
        name="get_ticket_context",
        description="Fetch the entire conversation history of a specific ticket ID. Used after list_open_tickets to read full context before drafting an internal note or reply.",
        inputSchema={
            "type": "object",
            "properties": {
                "ticket_id": {
                    "type": "integer",
                    "description": "The Gorgias ticket ID"
                }
            },
            "required": ["ticket_id"]
        }
    )


async def handle_get_ticket_context(
    client: GorgiasClient,
    arguments: dict[str, Any]
) -> TextContent:
    """Handle the get_ticket_context tool call."""
    try:
        validated_input = GetTicketContextInput(**arguments)
    except Exception as e:
        return TextContent(type="text", text="Error: Invalid input: " + str(e))

    ticket_id = validated_input.ticket_id

    try:
        messages = await client.get_ticket_messages(ticket_id)
        return TextContent(type="text", text=messages)
    except GorgiasAPIError as e:
        return TextContent(type="text", text="Error: " + str(e))
    except Exception as e:
        return TextContent(type="text", text="Error: " + str(e))
