"""Synchronous client for Agentic. Business operations are never retried automatically."""

import os
import re
from typing import Any

import httpx


class ApprovalRequired(Exception):
    def __init__(self, approval_id: str):
        self.approval_id = approval_id
        super().__init__(f"Owner approval required for request {approval_id}")


class Client:
    def __init__(self, gateway: str, token: str | None = None, *, timeout: float = 20):
        url = httpx.URL(gateway)
        local = url.scheme == "http" and url.host in {"localhost", "127.0.0.1", "::1"}
        if (
            not url.host
            or url.userinfo
            or url.query
            or url.fragment
            or url.path != "/"
            or not (url.scheme == "https" or local)
        ):
            raise ValueError("Use an HTTPS gateway origin or local loopback address.")
        self._token = token or os.environ.get("AGENTIC_TOKEN")
        if not self._token:
            raise ValueError(
                "Set AGENTIC_TOKEN to a temporary agent token from Integrations."
            )
        self._base = str(url).rstrip("/") + "/v1/"
        self._timeout = timeout

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        response = httpx.post(
            self._base + path,
            json=payload,
            headers={"Authorization": "Bearer " + self._token},
            timeout=self._timeout,
            follow_redirects=False,
            trust_env=False,
        )
        if response.status_code == 409:
            detail = response.json().get("detail")
            if isinstance(detail, dict) and detail.get("approval_id"):
                raise ApprovalRequired(detail["approval_id"])
        response.raise_for_status()
        return response.json()

    def check_in(self) -> dict[str, Any]:
        """Confirm client access without invoking a tool."""
        return self._post("integrations/check-in", {})

    def invoke(
        self, tool: str, parameters: dict[str, Any], *, lease_token: str | None = None
    ) -> dict[str, Any]:
        """Execute a scoped tool once or raise ApprovalRequired with a review ID."""
        if not re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,254}", tool):
            raise ValueError("Provide a registered tool name.")
        payload: dict[str, Any] = {"parameters": parameters}
        if lease_token:
            payload["lease_token"] = lease_token
        return self._post(f"tools/{tool}/invoke", payload)
