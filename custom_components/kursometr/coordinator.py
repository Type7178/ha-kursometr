"""Координатор обновления курсов."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_SCAN_INTERVAL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import CbrApi, CbrApiError
from .const import (
    CONF_CURRENCY,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)
from .rates_cache import RatesCache

_LOGGER = logging.getLogger(__name__)


@dataclass
class RateData:
    rate: float
    name: str
    nominal: int
    value: float
    date: str


def entry_scan_interval(entry: ConfigEntry) -> int:
    raw = entry.options.get(
        CONF_SCAN_INTERVAL,
        entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
    )
    try:
        interval = int(raw)
    except (TypeError, ValueError):
        return DEFAULT_SCAN_INTERVAL
    return max(MIN_SCAN_INTERVAL, min(interval, MAX_SCAN_INTERVAL))


class KursometrCoordinator(DataUpdateCoordinator):
    """Один координатор на валюту; HTTP-запросы дедуплицируются через RatesCache."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: CbrApi,
        cache: RatesCache,
        entry: ConfigEntry,
    ):
        super().__init__(
            hass,
            logger=_LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_CURRENCY]}",
            update_interval=timedelta(seconds=entry_scan_interval(entry)),
        )
        self.api = api
        self.cache = cache
        self.currency: str = entry.data[CONF_CURRENCY]

    def update_scan_interval(self, entry: ConfigEntry) -> None:
        """Меняем период без перезагрузки записи (сенсоры не сбрасываются)."""
        self.currency = entry.data[CONF_CURRENCY]
        self.update_interval = timedelta(seconds=entry_scan_interval(entry))

    async def _async_update_data(self) -> RateData:
        try:
            # Кэш отдаёт свежие данные без сети, если их уже получил
            # координатор другой валюты.
            rates = await self.cache.async_get(self.api)
        except CbrApiError as err:
            raise UpdateFailed(str(err)) from err

        item = rates.currencies.get(self.currency)
        if item is None:
            raise UpdateFailed(f"ЦБ больше не публикует {self.currency}")

        return RateData(
            rate=item.rate,
            name=item.name,
            nominal=item.nominal,
            value=item.value,
            date=rates.date,
        )
