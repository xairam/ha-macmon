"""Config flow for macmon."""
from __future__ import annotations

from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import callback

from .const import (
    CONF_SCAN_INTERVAL,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
)
from .coordinator import fetch_json


async def _try_connect(hass, host: str, port: int) -> dict[str, Any] | None:
    """Return macmon's data, or None when it cannot be reached."""
    try:
        return await fetch_json(hass, host, port)
    except (aiohttp.ClientError, TimeoutError, ValueError):
        return None


def _address_schema(host: str | None, port: int) -> dict:
    return {
        vol.Required(CONF_HOST, default=host) if host else vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=port): vol.All(int, vol.Range(min=1, max=65535)),
    }


def _address_in_use(hass, entry_id: str, unique_id: str) -> bool:
    """True when another macmon entry already uses host:port."""
    return any(
        e.unique_id == unique_id and e.entry_id != entry_id
        for e in hass.config_entries.async_entries(DOMAIN)
    )


class MacmonConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input[CONF_PORT]
            await self.async_set_unique_id(f"{host}:{port}")
            self._abort_if_unique_id_configured()
            try:
                data = await fetch_json(self.hass, host, port)
            except (aiohttp.ClientError, TimeoutError, ValueError):
                errors["base"] = "cannot_connect"
            else:
                soc = data.get("soc") or {}
                title = user_input.get(CONF_NAME) or soc.get("chip_name") or host
                return self.async_create_entry(
                    title=title,
                    data={CONF_HOST: host, CONF_PORT: port, CONF_NAME: title},
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
                vol.Optional(CONF_NAME): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the Mac's address (menu ⋮ → Reconfigure)."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input[CONF_PORT]
            unique_id = f"{host}:{port}"
            if _address_in_use(self.hass, entry.entry_id, unique_id):
                errors["base"] = "already_configured"
            elif await _try_connect(self.hass, host, port) is None:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    entry, unique_id=unique_id, data_updates={CONF_HOST: host, CONF_PORT: port}
                )
        schema = vol.Schema(_address_schema(entry.data[CONF_HOST], entry.data[CONF_PORT]))
        return self.async_show_form(step_id="reconfigure", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return MacmonOptionsFlow()


class MacmonOptionsFlow(OptionsFlow):
    """The Configure dialog: the Mac's address and the update interval."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self.config_entry
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input[CONF_PORT]
            options = {CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL]}
            unique_id = f"{host}:{port}"
            moved = host != entry.data[CONF_HOST] or port != entry.data[CONF_PORT]
            if moved and _address_in_use(self.hass, entry.entry_id, unique_id):
                errors["base"] = "already_configured"
            elif moved and await _try_connect(self.hass, host, port) is None:
                errors["base"] = "cannot_connect"
            else:
                # One update for address and options, so the entry reloads once.
                self.hass.config_entries.async_update_entry(
                    entry,
                    unique_id=unique_id,
                    data={**entry.data, CONF_HOST: host, CONF_PORT: port},
                    options=options,
                )
                return self.async_create_entry(data=options)

        defaults = user_input or {
            CONF_HOST: entry.data[CONF_HOST],
            CONF_PORT: entry.data[CONF_PORT],
            CONF_SCAN_INTERVAL: entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        }
        schema = vol.Schema(
            {
                **_address_schema(defaults[CONF_HOST], defaults[CONF_PORT]),
                vol.Required(CONF_SCAN_INTERVAL, default=defaults[CONF_SCAN_INTERVAL]): vol.All(
                    int, vol.Range(min=MIN_SCAN_INTERVAL, max=3600)
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
