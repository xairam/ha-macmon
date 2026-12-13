"""Polls the macmon HTTP server running on the Mac."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def fetch_json(hass: HomeAssistant, host: str, port: int) -> dict[str, Any]:
    """Fetch one snapshot from http://host:port/json."""
    session = async_get_clientsession(hass)
    url = f"http://{host}:{port}/json"
    async with asyncio.timeout(10):
        async with session.get(url) as resp:
            resp.raise_for_status()
            return await resp.json(content_type=None)


class MacmonCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetches the latest macmon metrics."""

    def __init__(self, hass: HomeAssistant, host: str, port: int, interval: int) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} {host}",
            update_interval=timedelta(seconds=interval),
        )
        self.host = host
        self.port = port

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await fetch_json(self.hass, self.host, self.port)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise UpdateFailed(f"Cannot reach macmon at {self.host}:{self.port}: {err}") from err
