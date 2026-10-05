"""DataUpdateCoordinator for CommaFeed (read-only apiKey polling)."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, TypedDict

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import CommaFeedApi
from .const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_SCAN_INTERVAL,
    CONF_VERIFY_SSL,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
)
from .exceptions import (
    CommaFeedAuthError,
    CommaFeedConnectionError,
    CommaFeedError,
)

_LOGGER = logging.getLogger(__name__)


class LatestEntry(TypedDict, total=False):
    id: str
    title: str | None
    author: str | None
    feed_name: str | None
    feed_id: str | None
    url: str | None
    date: datetime | None


class CommaFeedData(TypedDict):
    unread_total: int
    feeds_total: int
    categories_total: int
    starred_total: int
    latest: LatestEntry | None
    version: str | None
    online: bool


def _as_int(value: Any) -> int:
    try:
        if value is None or isinstance(value, bool):
            return 0
        return max(int(value), 0)
    except (TypeError, ValueError):
        return 0


def walk_tree(tree: dict[str, Any]) -> tuple[int, int, int]:
    """Walk the category tree: (unread_total, feeds_total, categories_total).

    Root node (id "all") is not counted as a category.
    """
    unread = 0
    feeds = 0
    categories = 0

    def _visit(node: dict[str, Any], is_root: bool = False) -> None:
        nonlocal unread, feeds, categories
        if not is_root:
            categories += 1
        for feed in node.get("feeds") or []:
            if not isinstance(feed, dict):
                continue
            feeds += 1
            unread += _as_int(feed.get("unread"))
        for child in node.get("children") or []:
            if isinstance(child, dict):
                _visit(child)

    _visit(tree, is_root=True)
    return unread, feeds, categories


def pick_latest(entries: list[dict[str, Any]]) -> LatestEntry | None:
    """Newest entry by date (epoch millis); None when the list is empty."""
    best: dict[str, Any] | None = None
    best_ts = -1
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        try:
            ts = int(entry.get("date", 0))
        except (TypeError, ValueError):
            continue
        if ts > best_ts:
            best_ts = ts
            best = entry
    if best is None or best_ts <= 0:
        return None
    return LatestEntry(
        id=str(best.get("id", "")),
        title=best.get("title"),
        author=best.get("author"),
        feed_name=best.get("feedName"),
        feed_id=str(best.get("feedId", "")) if best.get("feedId") else None,
        url=best.get("url"),
        date=datetime.fromtimestamp(best_ts / 1000, tz=timezone.utc),
    )


class CommaFeedCoordinator(DataUpdateCoordinator[CommaFeedData]):
    """Poll CommaFeed tree + latest + starred. Lightweight: ~4 GETs/cycle."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        minutes = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MINUTES)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=minutes),
            always_update=False,
        )
        data = entry.data
        self.api = CommaFeedApi(
            base_url=data[CONF_BASE_URL],
            api_key=data[CONF_API_KEY],
            verify_ssl=data.get(CONF_VERIFY_SSL, True),
        )

    async def _async_update_data(self) -> CommaFeedData:
        try:
            bundle = await self.api.async_get_all()
        except CommaFeedAuthError as err:
            raise ConfigEntryAuthFailed(f"CommaFeed auth failed: {err}") from err
        except CommaFeedConnectionError as err:
            raise UpdateFailed(f"CommaFeed connection failed: {err}") from err
        except CommaFeedError as err:
            raise UpdateFailed(f"CommaFeed request failed: {err}") from err

        unread, feeds, categories = walk_tree(bundle.get("tree", {}))
        info = bundle.get("info", {})
        return CommaFeedData(
            unread_total=unread,
            feeds_total=feeds,
            categories_total=categories,
            starred_total=int(bundle.get("starred_total", 0)),
            latest=pick_latest(bundle.get("latest", [])),
            version=info.get("version"),
            online=True,
        )
