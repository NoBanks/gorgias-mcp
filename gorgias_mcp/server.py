"""Gorgias MCP Server - AI agent tools for Gorgias e-commerce support helpdesk."""

import os
import sys
import json
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .client import GorgiasClient, GorgiasAPIError
from .schemas import (
    ListOpenTicketsInput,
    GetTicketContextInput,
    DraftInternalNoteInput,
    SendTicketReplyInput,
    GetCustomerHistoryInput,
)


APP_NAME = "gorgias-mcp"
APP_VERSION = "1.0.0"

server = Server(APP_NAME)


def _build_tool(
    name: str,
    description: str,
    input_schema: dict[str, Any],
) -> Tool:
    """Build a Tool object with the given parameters."""
    return Tool(
        name=name,
        description=description,
        inputSchema=input_schema,
    )


TOOLS = [
    _build_tool(
        name="list_open_tickets",
        description="Retrieve unresolved support tickets (status=open) to find customers needing help. Returns the top N tickets ordered by most-recent-update.",
        input_schema={
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "default": 30,
                    "minimum": 1,
                    "maximum": 100,
                    "description": "Maximum number of tickets to return",
                },
            },
            "required": [],
        },
    ),
    _build_tool(
        name="get_ticket_context",
        description="Fetch the entire conversation history of a specific ticket ID. Used after list_open_tickets to read full context before drafting an internal note or reply.",
        input_schema={
            "type": "object",
            "properties": {
                "ticket_id": {
                    "type": "integer",
                    "description": "The Gorgias ticket ID",
                },
            },
            "required": ["ticket_id"],
        },
    ),
    _build_tool(
        name="draft_internal_note",
        description="Leave an invisible internal note on a ticket with AI context, suggested replies, or pre-computed customer data for human agents. NEVER visible to the customer. This is the SAFE agent action path.",
        input_schema={
            "type": "object",
            "properties": {
                "ticket_id": {
                    "type": "integer",
                    "description": "The Gorgias ticket ID",
                },
                "body_text": {
                    "type": "string",
                    "description": "The internal note content (plain text)",
                },
                "sender_id": {
                    "type": "integer",
                    "description": "The Gorgias user ID acting as the note author",
                },
            },
            "required": ["ticket_id", "body_text", "sender_id"],
        },
    ),
    _build_tool(
        name="send_ticket_reply",
        description="Send an outward-facing reply directly to the customer. GATED by GORGIAS_ALLOW_OUTBOUND_REPLIES env var. Returns an error if the env var is not set to true. Use draft_internal_note for the safe path.",
        input_schema={
            "type": "object",
            "properties": {
                "ticket_id": {
                    "type": "integer",
                    "description": "The Gorgias ticket ID",
                },
                "body_text": {
                    "type": "string",
                    "description": "The reply content visible to customer",
                },
                "sender_id": {
                    "type": "integer",
                    "description": "The Gorgias user ID sending the reply",
                },
                "channel": {
                    "type": "string",
                    "enum": ["email", "chat"],
                    "default": "email",
                    "description": "The channel to send the reply through",
                },
            },
            "required": ["ticket_id", "body_text", "sender_id"],
        },
    ),
    _build_tool(
        name="get_customer_history",
        description="Look up a customer profile by email to retrieve their lifetime ticket count, any tags, and internal notes from prior interactions. Used to ground a draft reply in customer context.",
        input_schema={
            "type": "object",
            "properties": {
                "email_address": {
                    "type": "string",
                    "description": "The customer's email",
                },
            },
            "required": ["email_address"],
        },
    ),
]


@server.list_tools()
async def list_tools() -> list[Tool]:
    """Return the list of available tools."""
    return TOOLS


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool calls from the MCP client."""
    client = GorgiasClient()

    try:
        if name == "list_open_tickets":
            input_data = ListOpenTicketsInput(**arguments)
            limit = input_data.limit if input_data.limit is not None else 30
            result = await client.list_open_tickets(limit=limit)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "get_ticket_context":
            input_data = GetTicketContextInput(**arguments)
            result = await client.get_ticket_context(ticket_id=input_data.ticket_id)
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "draft_internal_note":
            input_data = DraftInternalNoteInput(**arguments)
            result = await client.draft_internal_note(
                ticket_id=input_data.ticket_id,
                body_text=input_data.body_text,
                sender_id=input_data.sender_id,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "send_ticket_reply":
            input_data = SendTicketReplyInput(**arguments)
            channel = input_data.channel if input_data.channel else "email"
            result = await client.send_ticket_reply(
                ticket_id=input_data.ticket_id,
                body_text=input_data.body_text,
                sender_id=input_data.sender_id,
                channel=channel,
            )
            return [TextContent(type="text", text=json.dumps(result))]

        elif name == "get_customer_history":
            input_data = GetCustomerHistoryInput(**arguments)
            result = await client.get_customer_history(email_address=input_data.email_address)
            return [TextContent(type="text", text=json.dumps(result))]

        else:
            error_result = {"error": "Unknown tool: " + name}
            return [TextContent(type="text", text=json.dumps(error_result))]

    except GorgiasAPIError as e:
        error_result = {"error": str(e)}
        return [TextContent(type="text", text=json.dumps(error_result))]
    except Exception as e:
        error_result = {"error": "Unexpected error: " + str(e)}
        return [TextContent(type="text", text=json.dumps(error_result))]


async def main() -> None:
    """Main entry point for the MCP server."""
    await stdio_server.serve(server)


def main_sync():
    """Synchronous entry point for console script."""
    import asyncio
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())
