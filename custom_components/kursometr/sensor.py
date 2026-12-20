"""Сенсор курса Курсометра."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTR_CURRENCY,
    ATTR_DATE,
    ATTR_NAME,
    ATTR_NOMINAL,
    ATTR_VALUE,
    DOMAIN,
)
from .coordinator import KursometrCoordinator, RateData

ICONS = {
    "USD": "mdi:currency-usd",
    "EUR": "mdi:currency-eur",
    "GBP": "mdi:currency-gbp",
    "JPY": "mdi:currency-jpy",
    "CNY": "mdi:currency-cny",
    "RUB": "mdi:currency-rub",
    "KRW": "mdi:currency-krw",
    "TRY": "mdi:currency-try",
    "CHF": "mdi:currency-chf",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: KursometrCoordinator = hass.data[DOMAIN]["entries"][entry.entry_id]
    async_add_entities([KursometrSensor(coordinator, entry)])


class KursometrSensor(
    CoordinatorEntity[KursometrCoordinator], SensorEntity
):
    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_native_unit_of_measurement = "RUB"
    _attr_has_entity_name = True
    _attr_translation_key = "rate"

    def __init__(self, coordinator: KursometrCoordinator, entry: ConfigEntry):
        super().__init__(coordinator)
        currency = coordinator.currency
        self._currency = currency
        self._attr_unique_id = f"{entry.entry_id}_{currency}"
        # Фолбэк на случай HA < 2024.7, где translation_key не даёт имени.
        self._attr_name = f"Курс {currency}"
        self._attr_suggested_display_precision = 4
        self._attr_icon = ICONS.get(currency, "mdi:cash")

    @property
    def native_value(self) -> float | None:
        data: RateData | None = self.coordinator.data
        return data.rate if data else None

    @property
    def extra_state_attributes(self) -> dict | None:
        data: RateData | None = self.coordinator.data
        if not data:
            return None
        return {
            ATTR_CURRENCY: self._currency,
            ATTR_NAME: data.name,
            ATTR_NOMINAL: data.nominal,
            ATTR_VALUE: data.value,
            ATTR_DATE: data.date,
        }

