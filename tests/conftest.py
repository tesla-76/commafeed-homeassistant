"""Fixtures for CommaFeed tests."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.commafeed.const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_VERIFY_SSL,
)

MOCK_CONFIG = {
    CONF_BASE_URL: "https://commafeed.example.com",
    CONF_API_KEY: "test-key",
    CONF_VERIFY_SSL: True,
}

MOCK_INFO = {"version": "6.0.0", "gitCommit": "abc123"}

MOCK_TREE = {
    "id": "all",
    "name": "All",
    "children": [
        {
            "id": "1",
            "name": "Tech",
            "children": [{"id": "2", "name": "Sub", "children": [], "feeds": []}],
            "feeds": [
                {"id": 10, "name": "Feed A", "unread": 3},
                {"id": 11, "name": "Feed B", "unread": 0},
            ],
        }
    ],
    "feeds": [{"id": 12, "name": "Top", "unread": 7}],
}

MOCK_ENTRIES = [
    {
        "id": "100",
        "title": "Old",
        "author": "A",
        "feedName": "Feed A",
        "feedId": "10",
        "url": "https://example.com/old",
        "date": 1700000000000,
    },
    {
        "id": "101",
        "title": "New",
        "author": "B",
        "feedName": "Top",
        "feedId": "12",
        "url": "https://example.com/new",
        "date": 1700000005000,
    },
]


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


@pytest.fixture
def mock_setup_entry() -> Generator[AsyncMock]:
    with patch(
        "custom_components.commafeed.async_setup_entry",
        return_value=True,
    ) as mock:
        yield mock
