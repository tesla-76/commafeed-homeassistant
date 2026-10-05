"""Test CommaFeed config flow (PHACC style; runs in CI on HA 2025+)."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.commafeed.const import DOMAIN
from custom_components.commafeed.exceptions import (
    CommaFeedAuthError,
    CommaFeedConnectionError,
)

from .conftest import MOCK_CONFIG, MOCK_INFO


def _patch_validate():
    return patch(
        "custom_components.commafeed.config_flow.CommaFeedApi",
        autospec=True,
    )


async def test_user_flow_success(
    hass: HomeAssistant, mock_setup_entry: AsyncMock
) -> None:
    with _patch_validate() as cls:
        inst = cls.return_value
        inst.async_validate = AsyncMock(return_value=MOCK_INFO)
        inst.async_close = AsyncMock(return_value=None)

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {}

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], dict(MOCK_CONFIG)
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["data"]["base_url"] == "https://commafeed.example.com"
        assert result["options"]["scan_interval"] == 5


async def test_user_flow_cannot_connect(hass: HomeAssistant) -> None:
    with _patch_validate() as cls:
        cls.return_value.async_validate = AsyncMock(
            side_effect=CommaFeedConnectionError("down")
        )
        cls.return_value.async_close = AsyncMock(return_value=None)

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], dict(MOCK_CONFIG)
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_invalid_auth(hass: HomeAssistant) -> None:
    with _patch_validate() as cls:
        cls.return_value.async_validate = AsyncMock(
            side_effect=CommaFeedAuthError("401")
        )
        cls.return_value.async_close = AsyncMock(return_value=None)

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], dict(MOCK_CONFIG)
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_auth"}
