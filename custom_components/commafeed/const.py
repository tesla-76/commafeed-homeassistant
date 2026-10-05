"""Constants for the CommaFeed integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "commafeed"

CONF_BASE_URL: Final = "base_url"
CONF_API_KEY: Final = "api_key"
CONF_VERIFY_SSL: Final = "verify_ssl"
CONF_SCAN_INTERVAL: Final = "scan_interval"

DEFAULT_SCAN_INTERVAL_MINUTES: Final = 5
MIN_SCAN_INTERVAL_MINUTES: Final = 1
MAX_SCAN_INTERVAL_MINUTES: Final = 60

DEFAULT_TIMEOUT_SECONDS: Final = 10
LATEST_LIMIT: Final = 5
STARRED_LIMIT: Final = 1000
