"""Интеграция Курсометр."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import CbrApi
from .const import DOMAIN, PLATFORMS
from .coordinator import KursometrCoordinator
from .rates_cache import RatesCache

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    hass.data.setdefault(DOMAIN, {"cache": RatesCache(), "entries": {}})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    shared = hass.data[DOMAIN]
    api = CbrApi(async_get_clientsession(hass))
    coordinator = KursometrCoordinator(hass, api, shared["cache"], entry)
    await coordinator.async_config_entry_first_refresh()

    shared["entries"][entry.entry_id] = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    hass.data[DOMAIN]["entries"].pop(entry.entry_id, None)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Без перезагрузки: меняем только интервал опроса у живого координатора."""
    coordinator = hass.data[DOMAIN]["entries"].get(entry.entry_id)
    if coordinator is not None:
        coordinator.update_scan_interval(entry)
