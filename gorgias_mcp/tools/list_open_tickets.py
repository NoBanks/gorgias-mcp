"""List open tickets tool for Gorgias MCP server."""

from typing import Any

from mcp.server.fastmcp import Context

from gorgias_mcp.client import GorgiasClient
from gorgias_mcp.schemas import ListOpenTicketsInput


def register_list_open_tickets(mcp, client: GorgiasClient) -> None:
    """Register the list_open_tickets tool with the MCP server."""

    @mcp.tool(
        name="list_open_tickets",
        description="Retrieve unresolved support tickets (status=open) to find customers needing help. Returns the top N tickets ordered by most-recent-update.",
        input_schema=ListOpenTicketsInput.model_json_schema(),
    )
    async def list_open_tickets(
        limit: int = 30,
        ctx: Context | None = None,
    ) -> dict[str, Any]:
        """
        List open tickets from Gorgias.

        Args:
            limit: Maximum number of tickets to return (1-100, default 30).
            ctx: MCP context (optional).

        Returns:
            Dictionary containing the list of open tickets.
        """
        # Validate limit bounds
        if limit < 1:
            limit = 1
        elif limit > 100:
            limit = 100

        # Build query parameters
        params = {
            "status": "open",
            "limit": limit,
            "order_by": "updated_datetime:desc",
        }

        # Make the API call
        result = await client.get("/tickets", params=params)

        return result
