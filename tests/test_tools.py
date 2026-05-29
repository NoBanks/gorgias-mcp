"""Tests for gorgias-mcp tools."""

import base64
import json
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from gorgias_mcp.client import GorgiasAPIError, GorgiasClient
from gorgias_mcp.schemas import (
    DraftInternalNoteInput,
    GetCustomerHistoryInput,
    GetTicketContextInput,
    ListOpenTicketsInput,
    SendTicketReplyInput,
)


@pytest.fixture
def mock_env():
    """Set up mock environment variables."""
    with patch.dict(
        os.environ,
        {
            "GORGIAS_DOMAIN": "test-store",
            "GORGIAS_EMAIL": "agent@example.com",
            "GORGIAS_API_KEY": "test-api-key-12345",
        },
        clear=True,
    ):
        yield


@pytest.fixture
def auth_header():
    """Generate expected auth header."""
    credentials = base64.b64encode(b"agent@example.com:test-api-key-12345").decode("ascii")
    return {"Authorization": f"Basic {credentials}"}


@pytest.fixture
def client(mock_env):
    """Create a GorgiasClient with mocked httpx client."""
    with patch("gorgias_mcp.client.httpx.AsyncClient") as mock_client_class:
        mock_client = AsyncMock()
        mock_client_class.return_value = mock_client
        client = GorgiasClient()
        client._client = mock_client
        yield client, mock_client


class TestListOpenTickets:
    """Tests for list_open_tickets tool."""

    @pytest.mark.asyncio
    async def test_list_open_tickets_default_limit(self, client, auth_header):
        """Test listing open tickets with default limit."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": 101,
                    "subject": "Where is my order?",
                    "status": "open",
                    "customer": {"id": 1, "email": "customer@example.com", "name": "John Doe"},
                    "updated_datetime": "2026-05-28T10:00:00Z",
                },
                {
                    "id": 102,
                    "subject": "Return request",
                    "status": "open",
                    "customer": {"id": 2, "email": "customer2@example.com", "name": "Jane Smith"},
                    "updated_datetime": "2026-05-28T09:00:00Z",
                },
            ]
        }
        mock_http.get.return_value = mock_response

        result = await tool_client.list_open_tickets()

        mock_http.get.assert_called_once()
        call_args = mock_http.get.call_args
        assert "test-store.gorgias.com/api/tickets" in call_args[0][0]
        assert call_args[1]["params"]["status"] == "open"
        assert call_args[1]["params"]["limit"] == 30
        assert call_args[1]["params"]["order_by"] == "updated_datetime:desc"
        assert call_args[1]["headers"] == auth_header
        assert len(result["data"]) == 2
        assert result["data"][0]["id"] == 101

    @pytest.mark.asyncio
    async def test_list_open_tickets_custom_limit(self, client, auth_header):
        """Test listing open tickets with custom limit."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": []}
        mock_http.get.return_value = mock_response

        input_data = ListOpenTicketsInput(limit=50)
        result = await tool_client.list_open_tickets(input_data)

        call_args = mock_http.get.call_args
        assert call_args[1]["params"]["limit"] == 50

    @pytest.mark.asyncio
    async def test_list_open_tickets_rate_limited(self, client):
        """Test handling of rate limit response."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_http.get.return_value = mock_response

        result = await tool_client.list_open_tickets()

        assert "error" in result
        assert "rate limited" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_list_open_tickets_api_error(self, client):
        """Test handling of API error."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_http.get.return_value = mock_response

        with pytest.raises(GorgiasAPIError) as exc_info:
            await tool_client.list_open_tickets()
        assert "500" in str(exc_info.value)


class TestGetTicketContext:
    """Tests for get_ticket_context tool."""

    @pytest.mark.asyncio
    async def test_get_ticket_context_success(self, client, auth_header):
        """Test fetching ticket conversation context."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": 1001,
                    "ticket_id": 101,
                    "sender": {"email": "customer@example.com", "name": "John Doe"},
                    "body_text": "I ordered 3 days ago but no tracking info.",
                    "source": {"type": "email"},
                    "created_datetime": "2026-05-28T10:00:00Z",
                },
                {
                    "id": 1002,
                    "ticket_id": 101,
                    "sender": {"email": "agent@example.com", "name": "Support Agent"},
                    "body_text": "Hi John, let me check that for you.",
                    "source": {"type": "email"},
                    "created_datetime": "2026-05-28T10:15:00Z",
                },
            ]
        }
        mock_http.get.return_value = mock_response

        input_data = GetTicketContextInput(ticket_id=101)
        result = await tool_client.get_ticket_context(input_data)

        mock_http.get.assert_called_once()
        call_args = mock_http.get.call_args
        assert "test-store.gorgias.com/api/tickets/101/messages" in call_args[0][0]
        assert call_args[1]["headers"] == auth_header
        assert len(result["data"]) == 2
        assert result["data"][0]["body_text"] == "I ordered 3 days ago but no tracking info."

    @pytest.mark.asyncio
    async def test_get_ticket_context_not_found(self, client):
        """Test handling of ticket not found."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.text = "Ticket not found"
        mock_http.get.return_value = mock_response

        input_data = GetTicketContextInput(ticket_id=99999)
        with pytest.raises(GorgiasAPIError) as exc_info:
            await tool_client.get_ticket_context(input_data)
        assert "404" in str(exc_info.value)


class TestDraftInternalNote:
    """Tests for draft_internal_note tool."""

    @pytest.mark.asyncio
    async def test_draft_internal_note_success(self, client, auth_header):
        """Test creating an internal note on a ticket."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {
            "data": {
                "id": 2001,
                "ticket_id": 101,
                "source": {"type": "internal-note"},
                "body_text": "AI suggested: Check shipment API for delays.",
                "created_datetime": "2026-05-28T11:00:00Z",
            }
        }
        mock_http.post.return_value = mock_response

        input_data = DraftInternalNoteInput(
            ticket_id=101,
            body_text="AI suggested: Check shipment API for delays.",
            sender_id=42,
        )
        result = await tool_client.draft_internal_note(input_data)

        mock_http.post.assert_called_once()
        call_args = mock_http.post.call_args
        assert "test-store.gorgias.com/api/tickets/101/messages" in call_args[0][0]
        assert call_args[1]["headers"] == auth_header
        request_body = json.loads(call_args[1]["content"])
        assert request_body["source"]["type"] == "internal-note"
        assert request_body["sender"]["id"] == 42
        assert request_body["body_text"] == "AI suggested: Check shipment API for delays."
        assert result["data"]["id"] == 2001

    @pytest.mark.asyncio
    async def test_draft_internal_note_empty_body(self, client, auth_header):
        """Test that empty body is allowed (API validation)."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {
            "data": {
                "id": 2002,
                "ticket_id": 101,
                "source": {"type": "internal-note"},
                "body_text": "",
                "created_datetime": "2026-05-28T11:05:00Z",
            }
        }
        mock_http.post.return_value = mock_response

        input_data = DraftInternalNoteInput(ticket_id=101, body_text="", sender_id=42)
        result = await tool_client.draft_internal_note(input_data)

        assert result["data"]["body_text"] == ""


class TestSendTicketReply:
    """Tests for send_ticket_reply tool."""

    @pytest.mark.asyncio
    async def test_send_ticket_reply_disabled_by_default(self, client):
        """Test that send_ticket_reply is disabled when env var is not set."""
        tool_client, mock_http = client

        input_data = SendTicketReplyInput(
            ticket_id=101,
            body_text="Your order has shipped!",
            sender_id=42,
        )
        result = await tool_client.send_ticket_reply(input_data)

        mock_http.post.assert_not_called()
        assert "error" in result
        assert "disabled" in result["error"].lower()
        assert "GORGIAS_ALLOW_OUTBOUND_REPLIES" in result["error"]

    @pytest.mark.asyncio
    async def test_send_ticket_reply_enabled_when_env_true(self, client, auth_header):
        """Test that send_ticket_reply works when env var is true."""
        with patch.dict(os.environ, {"GORGIAS_ALLOW_OUTBOUND_REPLIES": "true"}):
            tool_client, mock_http = client
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "data": {
                    "id": 3001,
                    "ticket_id": 101,
                    "source": {"type": "email"},
                    "body_text": "Your order has shipped!",
                    "created_datetime": "2026-05-28T12:00:00Z",
                }
            }
            mock_http.post.return_value = mock_response

            input_data = SendTicketReplyInput(
                ticket_id=101,
                body_text="Your order has shipped!",
                sender_id=42,
            )
            result = await tool_client.send_ticket_reply(input_data)

            mock_http.post.assert_called_once()
            call_args = mock_http.post.call_args
            request_body = json.loads(call_args[1]["content"])
            assert request_body["source"]["type"] == "email"
            assert result["data"]["id"] == 3001

    @pytest.mark.asyncio
    async def test_send_ticket_reply_chat_channel(self, client, auth_header):
        """Test sending reply via chat channel."""
        with patch.dict(os.environ, {"GORGIAS_ALLOW_OUTBOUND_REPLIES": "true"}):
            tool_client, mock_http = client
            mock_response = MagicMock()
            mock_response.status_code = 201
            mock_response.json.return_value = {
                "data": {
                    "id": 3002,
                    "ticket_id": 102,
                    "source": {"type": "chat"},
                    "body_text": "Hi! Let me help you.",
                    "created_datetime": "2026-05-28T12:05:00Z",
                }
            }
            mock_http.post.return_value = mock_response

            input_data = SendTicketReplyInput(
                ticket_id=102,
                body_text="Hi! Let me help you.",
                sender_id=42,
                channel="chat",
            )
            result = await tool_client.send_ticket_reply(input_data)

            call_args = mock_http.post.call_args
            request_body = json.loads(call_args[1]["content"])
            assert request_body["source"]["type"] == "chat"

    @pytest.mark.asyncio
    async def test_send_ticket_reply_not_enabled_for_false_string(self, client):
        """Test that send_ticket_reply is disabled when env var is 'false'."""
        with patch.dict(os.environ, {"GORGIAS_ALLOW_OUTBOUND_REPLIES": "false"}):
            tool_client, mock_http = client

            input_data = SendTicketReplyInput(
                ticket_id=101,
                body_text="Test reply",
                sender_id=42,
            )
            result = await tool_client.send_ticket_reply(input_data)

            assert "error" in result
            assert "disabled" in result["error"].lower()


class TestGetCustomerHistory:
    """Tests for get_customer_history tool."""

    @pytest.mark.asyncio
    async def test_get_customer_history_success(self, client, auth_header):
        """Test looking up customer by email."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {
                    "id": 501,
                    "email": "customer@example.com",
                    "name": "John Doe",
                    "note": "VIP customer, handle with care",
                    "tags": ["vip", "repeat-buyer"],
                    "created_datetime": "2025-01-15T08:00:00Z",
                }
            ]
        }
        mock_http.get.return_value = mock_response

        input_data = GetCustomerHistoryInput(email_address="customer@example.com")
        result = await tool_client.get_customer_history(input_data)

        mock_http.get.assert_called_once()
        call_args = mock_http.get.call_args
        assert "test-store.gorgias.com/api/customers" in call_args[0][0]
        assert call_args[1]["params"]["email"] == "customer@example.com"
        assert call_args[1]["headers"] == auth_header
        assert result["data"][0]["name"] == "John Doe"
        assert "vip" in result["data"][0]["tags"]

    @pytest.mark.asyncio
    async def test_get_customer_history_not_found(self, client):
        """Test handling of customer not found."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": []}
        mock_http.get.return_value = mock_response

        input_data = GetCustomerHistoryInput(email_address="nonexistent@example.com")
        result = await tool_client.get_customer_history(input_data)

        assert result["data"] == []

    @pytest.mark.asyncio
    async def test_get_customer_history_with_special_characters(self, client, auth_header):
        """Test looking up customer with special characters in email."""
        tool_client, mock_http = client
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": []}
        mock_http.get.return_value = mock_response

        input_data = GetCustomerHistoryInput(email_address="user+tag@example.com")
        await tool_client.get_customer_history(input_data)

        call_args = mock_http.get.call_args
        assert call_args[1]["params"]["email"] == "user+tag@example.com"


class TestGorgiasClientInitialization:
    """Tests for GorgiasClient initialization and configuration."""

    def test_client_requires_domain(self):
        """Test that client raises error without GORGIAS_DOMAIN."""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError) as exc_info:
                GorgiasClient()
            assert "GORGIAS_DOMAIN" in str(exc_info.value)

    def test_client_requires_email(self):
        """Test that client raises error without GORGIAS_EMAIL."""
        with patch.dict(
            os.environ, {"GORGIAS_DOMAIN": "test-store"}, clear=True
        ):
            with pytest.raises(ValueError) as exc_info:
                GorgiasClient()
            assert "GORGIAS_EMAIL" in str(exc_info.value)

    def test_client_requires_api_key(self):
        """Test that client raises error without GORGIAS_API_KEY."""
        with patch.dict(
            os.environ,
            {"GORGIAS_DOMAIN": "test-store", "GORGIAS_EMAIL": "test@example.com"},
            clear=True,
        ):
            with pytest.raises(ValueError) as exc_info:
                GorgiasClient()
            assert "GORGIAS_API_KEY" in str(exc_info.value)

    def test_client_base_url_construction(self, mock_env):
        """Test that base URL is correctly constructed."""
        client = GorgiasClient()
        assert client.base_url == "https://test-store.gorgias.com/api"

    def test_client_auth_header_format(self, mock_env):
        """Test that auth header is correctly formatted."""
        client = GorgiasClient()
        expected_credentials = base64.b64encode(
            b"agent@example.com:test-api-key-12345"
        ).decode("ascii")
        assert client.auth_header == {"Authorization": f"Basic {expected_credentials}"}


class TestSchemaValidation:
    """Tests for Pydantic schema validation."""

    def test_list_open_tickets_input_defaults(self):
        """Test ListOpenTicketsInput default values."""
        input_data = ListOpenTicketsInput()
        assert input_data.limit == 30

    def test_list_open_tickets_input_custom_limit(self):
        """Test ListOpenTicketsInput with custom limit."""
        input_data = ListOpenTicketsInput(limit=50)
        assert input_data.limit == 50

    def test_list_open_tickets_input_max_limit(self):
        """Test ListOpenTicketsInput rejects limit over 100."""
        with pytest.raises(ValueError):
            ListOpenTicketsInput(limit=150)

    def test_list_open_tickets_input_min_limit(self):
        """Test ListOpenTicketsInput rejects limit below 1."""
        with pytest.raises(ValueError):
            ListOpenTicketsInput(limit=0)

    def test_get_ticket_context_requires_ticket_id(self):
        """Test GetTicketContextInput requires ticket_id."""
        with pytest.raises(ValueError):
            GetTicketContextInput()

    def test_draft_internal_note_requires_fields(self):
        """Test DraftInternalNoteInput requires all fields."""
        with pytest.raises(ValueError):
            DraftInternalNoteInput(ticket_id=101)

    def test_send_ticket_reply_default_channel(self):
        """Test SendTicketReplyInput default channel is email."""
        input_data = SendTicketReplyInput(
            ticket_id=101, body_text="Test", sender_id=42
        )
        assert input_data.channel == "email"

    def test_send_ticket_reply_valid_channels(self):
        """Test SendTicketReplyInput accepts valid channels."""
        input_data = SendTicketReplyInput(
            ticket_id=101, body_text="Test", sender_id=42, channel="chat"
        )
        assert input_data.channel == "chat"

    def test_send_ticket_reply_invalid_channel(self):
        """Test SendTicketReplyInput rejects invalid channel."""
        with pytest.raises(ValueError):
            SendTicketReplyInput(
                ticket_id=101, body_text="Test", sender_id=42, channel="sms"
            )

    def test_get_customer_history_requires_email(self):
        """Test GetCustomerHistoryInput requires email."""
        with pytest.raises(ValueError):
            GetCustomerHistoryInput()
