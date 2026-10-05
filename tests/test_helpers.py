"""Tests for pure helpers (no HA needed): tree walk + latest pick."""

from datetime import datetime, timezone

from custom_components.commafeed.api import normalize_base_url
from custom_components.commafeed.coordinator import pick_latest, walk_tree

from .conftest import MOCK_ENTRIES, MOCK_TREE


def test_normalize_base_url() -> None:
    assert (
        normalize_base_url("commafeed.example.com/") == "http://commafeed.example.com"
    )
    assert (
        normalize_base_url("https://commafeed.example.com/")
        == "https://commafeed.example.com"
    )


def test_walk_tree_counts() -> None:
    # unread 3 + 0 + 7, feeds 3, categories Tech + Sub (root excluded).
    assert walk_tree(MOCK_TREE) == (10, 3, 2)


def test_walk_tree_empty() -> None:
    assert walk_tree({}) == (0, 0, 0)
    assert walk_tree({"id": "all"}) == (0, 0, 0)


def test_pick_latest() -> None:
    latest = pick_latest(MOCK_ENTRIES)
    assert latest is not None
    assert latest["id"] == "101"
    assert latest["title"] == "New"
    assert latest["author"] == "B"
    assert latest["feed_name"] == "Top"
    assert latest["url"] == "https://example.com/new"
    assert latest["date"] == datetime(2023, 11, 14, 22, 13, 25, tzinfo=timezone.utc)


def test_pick_latest_empty_or_invalid() -> None:
    assert pick_latest([]) is None
    assert pick_latest([{"id": "x"}]) is None
    assert pick_latest([{"id": "x", "date": "nan"}]) is None
