"""Minimal async client for CommaFeed (read-only, apiKey auth).

Auth: apiKey is sent as ``?apiKey=`` query param and is honored by the
server on GET requests only. All v1 calls are GET.
"""

from __future__ import annotations

import asyncio
import logging
import ssl
from typing import Any

import aiohttp

from .const import DEFAULT_TIMEOUT_SECONDS, LATEST_LIMIT, STARRED_LIMIT
from .exceptions import (
    CommaFeedAuthError,
    CommaFeedConnectionError,
    CommaFeedError,
)

_LOGGER = logging.getLogger(__name__)


def normalize_base_url(raw: str) -> str:
    """Normalize user input to ``http(s)://host`` without trailing slash."""
    value = (raw or "").strip().rstrip("/")
    if not value:
        return value
    if "://" not in value:
        value = f"http://{value}"
    return value


class CommaFeedApi:
    """Lightweight CommaFeed API wrapper with a single shared session."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        verify_ssl: bool = True,
    ) -> None:
        self.base_url = normalize_base_url(base_url)
        self.api_key = api_key
        # aiohttp verifies by default; opt-out only via explicit UI flag.
        self.verify_ssl: bool | ssl.SSLContext = (
            verify_ssl if verify_ssl else ssl._create_unverified_context()  # noqa: SLF001
        )
        self._session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=DEFAULT_TIMEOUT_SECONDS)
            connector = aiohttp.TCPConnector(limit=4)
            self._session = aiohttp.ClientSession(timeout=timeout, connector=connector)
        return self._session

    async def async_close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()

    async def _request(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        auth: bool = True,
    ) -> Any:
        session = await self._get_session()
        query = dict(params or {})
        if auth:
            query["apiKey"] = self.api_key
        url = self.base_url + path
        try:
            async with session.get(
                url,
                headers={"Accept": "application/json"},
                params=query,
                ssl=self.verify_ssl,
            ) as resp:
                if resp.status in (401, 403):
                    raise CommaFeedAuthError(f"HTTP {resp.status} for {path}")
                if resp.status == 429:
                    retry = resp.headers.get("Retry-After", "unknown")
                    raise CommaFeedError(f"Rate limited (Retry-After: {retry})")
                if resp.status >= 400:
                    body = (await resp.text())[:200]
                    raise CommaFeedError(f"HTTP {resp.status} for {path}: {body}")
                if "json" in resp.content_type:
                    return await resp.json()
                return await resp.text()
        except (CommaFeedAuthError, CommaFeedError):
            raise
        except asyncio.TimeoutError as err:
            raise CommaFeedConnectionError(f"Timeout for {path}: {err}") from err
        except aiohttp.ClientError as err:
            raise CommaFeedConnectionError(
                f"Connection failed for {path}: {err}"
            ) from err

    async def async_get_server_info(self) -> dict[str, Any]:
        """GET /rest/server/get — public, no auth needed. Returns version."""
        data = await self._request("/rest/server/get", auth=False)
        return data if isinstance(data, dict) else {}

    async def async_get_tree(self) -> dict[str, Any]:
        """GET /rest/category/get — full tree with per-feed unread counts."""
        data = await self._request("/rest/category/get")
        return data if isinstance(data, dict) else {}

    async def async_get_latest(
        self, *, limit: int = LATEST_LIMIT
    ) -> list[dict[str, Any]]:
        """Latest entries across all feeds (newest first)."""
        data = await self._request(
            "/rest/category/entries",
            params={
                "id": "all",
                "readType": "all",
                "order": "desc",
                "limit": limit,
            },
        )
        if isinstance(data, dict) and isinstance(data.get("entries"), list):
            return data["entries"]
        return []

    async def async_get_starred_count(self) -> int:
        """Number of starred entries (ids only, capped at STARRED_LIMIT)."""
        data = await self._request(
            "/rest/category/entries",
            params={"id": "starred", "limit": STARRED_LIMIT, "onlyIds": "true"},
        )
        if isinstance(data, dict) and isinstance(data.get("entries"), list):
            return len(data["entries"])
        return 0

    async def async_validate(self) -> dict[str, Any]:
        """Validate connectivity + api key. Returns server info."""
        info = await self.async_get_server_info()
        # Auth probe: tree requires a valid api key.
        await self.async_get_tree()
        return info

    async def async_get_all(self) -> dict[str, Any]:
        """Fetch everything the coordinator needs (4 parallel GETs)."""
        info, tree, latest, starred = await asyncio.gather(
            self.async_get_server_info(),
            self.async_get_tree(),
            self.async_get_latest(),
            self.async_get_starred_count(),
        )
        return {
            "info": info,
            "tree": tree,
            "latest": latest,
            "starred_total": starred,
        }
