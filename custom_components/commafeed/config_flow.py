"""Config flow for CommaFeed (apiKey auth, read-only v1)."""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlparse

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback

from .api import CommaFeedApi, normalize_base_url
from .const import (
    CONF_API_KEY,
    CONF_BASE_URL,
    CONF_SCAN_INTERVAL,
    CONF_VERIFY_SSL,
    DEFAULT_SCAN_INTERVAL_MINUTES,
    DOMAIN,
    MAX_SCAN_INTERVAL_MINUTES,
    MIN_SCAN_INTERVAL_MINUTES,
)
from .exceptions import (
    CommaFeedAuthError,
    CommaFeedConnectionError,
    CommaFeedError,
)

_LOGGER = logging.getLogger(__name__)


def _unique_id_for(base_url: str) -> str:
    parsed = urlparse(normalize_base_url(base_url).lower())
    return f"commafeed_{parsed.netloc}".replace(":", "_")


class CommaFeedConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle setup + reauth for CommaFeed."""

    VERSION = 1
    MINOR_VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            base_url = normalize_base_url(user_input[CONF_BASE_URL])
            try:
                await self._async_validate(
                    base_url,
                    user_input[CONF_API_KEY],
                    user_input.get(CONF_VERIFY_SSL, True),
                )
            except CommaFeedAuthError:
                errors["base"] = "invalid_auth"
            except CommaFeedConnectionError:
                errors["base"] = "cannot_connect"
            except CommaFeedError:
                errors["base"] = "unknown"
            except Exception:  # noqa: BLE001 - map to form error, never crash flow
                _LOGGER.exception("Unexpected CommaFeed validation error")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(_unique_id_for(base_url))
                self._abort_if_unique_id_configured()
                title = f"CommaFeed {urlparse(base_url).netloc}"
                data = {
                    CONF_BASE_URL: base_url,
                    CONF_API_KEY: user_input[CONF_API_KEY],
                    CONF_VERIFY_SSL: user_input.get(CONF_VERIFY_SSL, True),
                }
                options = {CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL_MINUTES}
                return self.async_create_entry(title=title, data=data, options=options)

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_BASE_URL, default="https://commafeed.example.com"
                    ): str,
                    vol.Required(CONF_API_KEY): str,
                    vol.Optional(CONF_VERIFY_SSL, default=True): bool,
                }
            ),
            errors=errors,
        )

    async def _async_validate(
        self, base_url: str, api_key: str, verify_ssl: bool
    ) -> dict[str, Any]:
        api = CommaFeedApi(base_url, api_key, verify_ssl=verify_ssl)
        try:
            return await api.async_validate()
        finally:
            await api.async_close()

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        reauth_entry = self._get_reauth_entry()
        if user_input is not None:
            data = {
                **reauth_entry.data,
                CONF_API_KEY: user_input[CONF_API_KEY],
                CONF_VERIFY_SSL: user_input.get(
                    CONF_VERIFY_SSL, reauth_entry.data.get(CONF_VERIFY_SSL, True)
                ),
            }
            try:
                await self._async_validate(
                    data[CONF_BASE_URL],
                    data[CONF_API_KEY],
                    data.get(CONF_VERIFY_SSL, True),
                )
            except CommaFeedAuthError:
                errors["base"] = "invalid_auth"
            except CommaFeedConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected CommaFeed reauth error")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(_unique_id_for(data[CONF_BASE_URL]))
                self._abort_if_unique_id_mismatch(reason="wrong_account")
                return self.async_update_reload_and_abort(reauth_entry, data=data)
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_API_KEY): str,
                    vol.Optional(
                        CONF_VERIFY_SSL,
                        default=reauth_entry.data.get(CONF_VERIFY_SSL, True),
                    ): bool,
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return CommaFeedOptionsFlow()


class CommaFeedOptionsFlow(OptionsFlow):
    """Polling interval only — connection stays in entry.data."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_SCAN_INTERVAL,
                        default=self.config_entry.options.get(
                            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MINUTES
                        ),
                    ): vol.All(
                        vol.Coerce(int),
                        vol.Range(
                            min=MIN_SCAN_INTERVAL_MINUTES,
                            max=MAX_SCAN_INTERVAL_MINUTES,
                        ),
                    ),
                }
            ),
        )
