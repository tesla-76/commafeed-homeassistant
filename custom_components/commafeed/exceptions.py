"""Exceptions for the CommaFeed integration."""

from __future__ import annotations


class CommaFeedError(Exception):
    """Base error for CommaFeed API failures."""


class CommaFeedAuthError(CommaFeedError):
    """Authentication failed (invalid api key)."""


class CommaFeedConnectionError(CommaFeedError):
    """Network, DNS, TLS or timeout failure reaching CommaFeed."""
