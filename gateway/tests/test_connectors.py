"""Exercise the real connector implementations with local transport doubles."""

from unittest.mock import AsyncMock, patch

import httpx

from gateway.connectors import build_connector


async def test_http_request_and_response():
    tool = build_connector("http", {"allowlist": ["example.com"]})
    with (
        patch("gateway.connectors.http._is_private_ip", return_value=False),
        patch(
            "httpx.AsyncClient.request", return_value=httpx.Response(200, json={"count": 2})
        ) as send,
    ):
        result = await tool.execute({"url": "https://example.com/reports"}, "injected")
    assert send.call_args.kwargs["headers"]["Authorization"] == "Bearer injected"
    assert result["body"] == {"count": 2} and "injected" not in str(result)


async def test_postgres_binds_and_closes():
    conn = AsyncMock()
    conn.fetch.return_value = [{"total": 3}]
    tool = build_connector("postgres", {"dbname": "reports"})
    with patch("asyncpg.connect", return_value=conn):
        rows = await tool.execute({"query": "SELECT $1 AS total", "parameters": [3]}, "injected")
    conn.fetch.assert_awaited_once_with("SELECT $1 AS total", 3)
    conn.close.assert_awaited_once()
    assert rows == {"rows": [{"total": 3}], "row_count": 1}


async def test_smtp_transports_email_without_credentials_in_message():
    tool = build_connector("smtp", {"host": "smtp.example.com"})
    with patch("gateway.connectors.smtp.smtplib.SMTP") as transport:
        sent = await tool.execute(
            {
                "to": "team@example.com",
                "subject": "Review",
                "body": "Hello",
                "user": "finance",
                "html": "<b>Hello</b>",
            },
            "injected",
        )
    smtp = transport.return_value.__enter__.return_value
    smtp.starttls.assert_called_once()
    smtp.login.assert_called_once_with("finance", "injected")
    assert sent == {"sent": True}
    assert "injected" not in str(smtp.send_message.call_args.args[0])
