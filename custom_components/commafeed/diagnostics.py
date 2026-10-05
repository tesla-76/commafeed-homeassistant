"""Diagnostics for CommaFeed (PII redacted)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import CommaFeedConfigEntry

TO_REDACT = {
    "api_key",
    "token",
    "password",
    "secret",
    "username",
    "email",
    "author",
    "title",
    "url",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: CommaFeedConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    data = coordinator.data or {}
    latest = data.get("latest") or {}
    safe = {
        "unread_total": data.get("unread_total"),
        "feeds_total": data.get("feeds_total"),
        "categories_total": data.get("categories_total"),
        "starred_total": data.get("starred_total"),
        "version": data.get("version"),
        "latest_date": (latest["date"].isoformat() if latest.get("date") else None),
    }
    return {
        "config_entry": {
            "entry_id": entry.entry_id,
            "version": entry.version,
            "minor_version": entry.minor_version,
            "domain": entry.domain,
            "title": entry.title,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": dict(entry.options),
        },
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "update_interval": str(coordinator.update_interval),
            "data": async_redact_data(safe, TO_REDACT),
        },
    }
