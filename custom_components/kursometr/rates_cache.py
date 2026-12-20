"""Общий кэш курсов ЦБ для всех записей конфигурации.

daily_json.js содержит ВСЕ валюты одним запросом. Без кэша каждая запись
(каждая валюта) тянет полный JSON независимо — при 10 добавленных валютах
это 10 одинаковых запросов на каждый интервал обновления. Кэш дедуплицирует
запросы: параллельные вызовы ждут один fetch, а свежие данные (< TTL)
возвращаются без обращения к сети.
"""

from __future__ import annotations

import asyncio
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .api import CbrApi, CbrRates

DEFAULT_TTL = 3600.0


class RatesCache:
    def __init__(self, ttl: float = DEFAULT_TTL):
        self._ttl = ttl
        self._rates: CbrRates | None = None
        self._fetched_at: float = 0.0
        self._lock = asyncio.Lock()

    async def async_get(self, api: CbrApi, *, force: bool = False) -> CbrRates:
        now = time.monotonic()
        if not force and self._rates is not None and now - self._fetched_at < self._ttl:
            return self._rates

        async with self._lock:
            # Другая задача могла обновить кэш, пока мы ждали блокировку.
            now = time.monotonic()
            if (
                not force
                and self._rates is not None
                and now - self._fetched_at < self._ttl
            ):
                return self._rates
            rates = await api.async_get_rates()
            self._rates = rates
            self._fetched_at = now
            return rates
