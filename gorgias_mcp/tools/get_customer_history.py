"""Tool to look up customer history by email address."""

from typing import Any

from mcp.server.fastmcp import FastMCP

from gorgias_mcp.schemas import GetCustomerHistoryInput
from gorgias_mcp.client import GorgiasClient, GorgiasAPIError


def register_get_customer_history(mcp: FastMCP) -> None:
    """Register the get_customer_history tool with the MCP server."""

    @mcp.tool(
        name="get_customer_history",
        description=(
            "Look up a customer profile by email to retrieve their lifetime ticket count, "
            "any tags, and internal notes from prior interactions. Used to ground a draft "
            "reply in customer context."
        ),
        input_schema=GetCustomerHistoryInput.model_json_schema(),
    )
    async def get_customer_history(
        email_address: str,
    ) -> str:
        """
        Look up customer history by email address.

        Args:
            email_address: The customer's email address.

        Returns:
            JSON string containing customer data or error message.
        """
        try:
            client = GorgiasClient()
            result = await client.get_customer_history(email_address)
            return result
        except GorgiasAPIError as e:
            return '{"error": "' + str(e) + '"}'
        except Exception as e:
            return '{"error": "Unexpected error: ' + str(e) + '"}'
