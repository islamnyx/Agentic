"""Read the authenticated n8n workflow catalog. Never forward workflow definitions."""

import asyncio
import ipaddress
import json
import re
import socket
from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException

from gateway.core.config import settings

BAD_URL = "Enter the n8n workspace address, for example https://team.app.n8n.cloud."
BAD_PAGE = "n8n returned an incomplete workflow list. Check the workspace address and try again."
MAX_BYTES = 32 * 1024 * 1024


def normalize(raw: str) -> str:
    value = raw.strip().rstrip("/")
    if not value or len(value) > 512 or any(c.isspace() or c in "\\?#@" for c in value):
        raise HTTPException(422, BAD_URL)
    if "://" not in value:
        value = "https://" + value
    try:
        parts = urlsplit(value)
        host = (parts.hostname or "").encode("idna").decode("ascii").lower()
        port = parts.port
    except (ValueError, UnicodeError):
        raise HTTPException(422, BAD_URL) from None
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", host) or not re.fullmatch(
        r"(/[a-zA-Z0-9_-]+)*", parts.path
    ):
        raise HTTPException(422, BAD_URL)
    suffix = (
        "" if port is None or (parts.scheme, port) in {("https", 443), ("http", 80)} else f":{port}"
    )
    # People often copy the page where they just created their API key.
    # Self-hosted workspaces can have a custom deployment path.
    path = parts.path.removesuffix("/api/v1")
    if host.endswith(".app.n8n.cloud") and path.startswith(
        ("/home/", "/workflow/", "/projects/", "/settings/")
    ):
        path = ""
    base = f"{parts.scheme}://{host}{suffix}{path}"
    if len(base) > 512 or parts.scheme not in ("http", "https"):
        raise HTTPException(422, BAD_URL)
    if base != settings.N8N_TRUSTED_BASE_URL.rstrip("/") and (parts.scheme != "https" or suffix):
        raise HTTPException(
            422, "Use HTTPS or ask your administrator to configure this internal n8n address."
        )
    return base


async def destination(base: str) -> tuple[httpx.URL, dict]:
    url = httpx.URL(base + "/api/v1/workflows")
    if base == settings.N8N_TRUSTED_BASE_URL.rstrip("/"):
        return url, {}
    # Resolve once, validate all answers and pin the actual connection to one
    # public address. TLS still verifies the original hostname.
    addresses = await asyncio.get_running_loop().getaddrinfo(url.host, 443, type=socket.SOCK_STREAM)
    ips = [ipaddress.ip_address(item[4][0]) for item in addresses]
    if not ips or any(not ip.is_global or ip.is_multicast for ip in ips):
        raise HTTPException(422, "Ask your administrator to configure this internal n8n address.")
    ip = min(ips, key=lambda addr: addr.version)
    return url.copy_with(host=str(ip)), {"sni_hostname": url.host}


async def read_page(response: httpx.Response) -> dict:
    errors = {
        401: "n8n rejected that key. Copy a current API key from the same workspace.",
        403: "This n8n key needs permission to list workflows (workflow:list).",
        404: "The n8n API was not found. Use the workspace address without /api/v1.",
        429: "n8n is busy. Wait a moment before refreshing.",
    }
    if response.status_code != 200:
        raise HTTPException(
            502,
            errors.get(
                response.status_code,
                "n8n could not list workflows. Check the address and try again.",
            ),
        )
    body = bytearray()
    async for chunk in response.aiter_bytes():
        if len(body) + len(chunk) > MAX_BYTES:
            raise HTTPException(
                502, "This n8n page is too large to sync. Existing selections are unchanged."
            )
        body.extend(chunk)
    doc = json.loads(body)
    if not isinstance(doc, dict) or not isinstance(doc.get("data"), list):
        raise HTTPException(502, BAD_PAGE)
    return doc


def summary(row: dict) -> dict:
    if not isinstance(row, dict):
        raise HTTPException(502, BAD_PAGE)
    key = row.get("id")
    name = row.get("name")
    if (
        not isinstance(key, str)
        or not key
        or len(key) > 128
        or not isinstance(name, str)
        or not isinstance(row.get("active"), bool)
    ):
        raise HTTPException(502, BAD_PAGE)
    return {
        "id": key,
        "name": name[:512],
        "active": row["active"],
        "archived": row.get("isArchived") is True,
    }


async def discover(base: str, key: str) -> list[dict]:
    base = normalize(base)
    workflows = {}
    seen = set()
    params = {"limit": "100", "excludePinnedData": "true"}
    try:
        async with asyncio.timeout(45):
            url, extensions = await destination(base)
            headers = {
                "X-N8N-API-KEY": key,
                "Host": urlsplit(base).netloc,
                "Accept": "application/json",
            }
            async with httpx.AsyncClient(
                trust_env=False, follow_redirects=False, timeout=15
            ) as client:
                while True:
                    async with client.stream(
                        "GET", url, headers=headers, params=params, extensions=extensions
                    ) as response:
                        doc = await read_page(response)
                    for row in doc["data"]:
                        item = summary(row)
                        workflows[item["id"]] = item
                    cursor = doc.get("nextCursor")
                    if cursor is None or cursor == "":
                        break
                    if (
                        not isinstance(cursor, str)
                        or len(cursor) > 4096
                        or cursor in seen
                        or len(seen) >= 1000
                    ):
                        raise HTTPException(502, BAD_PAGE)
                    seen.add(cursor)
                    params["cursor"] = cursor
    except (TimeoutError, httpx.TimeoutException):
        raise HTTPException(504, "n8n took too long to respond. Please retry.") from None
    except (httpx.HTTPError, OSError):
        raise HTTPException(
            502, "Agentic could not reach n8n. Check the address and network access."
        ) from None
    except (ValueError, RecursionError):
        raise HTTPException(502, BAD_PAGE) from None
    return sorted(workflows.values(), key=lambda row: (row["name"].casefold(), row["id"]))
