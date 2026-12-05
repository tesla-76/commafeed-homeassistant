"""Fixtures for CommaFeed tests."""

from __future__ import annotations

import sys
from collections.abc import Generator
from unittest.mock import AsyncMock, patch

import pytest
import pytest_socket

from custom_components.commafeed.const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_VERIFY_SSL,
)

# The Home Assistant test harness imports its event loop policy, which on
# Windows needs a socket pair; pytest-socket's global block would break every
# fixture. Tests here never touch the network (the API is mocked), so the
# block is neutralized on Windows only.
if sys.platform == "win32":  # pragma: no cover - platform specific
    pytest_socket.disable_socket = lambda *args, **kwargs: None  # noqa: ARG005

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


@pytest.fixture
def mock_api() -> Generator[AsyncMock]:
    with patch(
        "custom_components.commafeed.coordinator.CommaFeedApi", autospec=True
    ) as cls:
        inst = cls.return_value
        inst.async_get_all = AsyncMock(
            return_value={
                "info": MOCK_INFO,
                "tree": MOCK_TREE,
                "latest": MOCK_ENTRIES,
                "starred_total": 2,
            }
        )
        inst.async_close = AsyncMock(return_value=None)
        yield inst
