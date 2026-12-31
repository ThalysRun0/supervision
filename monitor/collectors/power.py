from __future__ import annotations

from datetime import datetime

import pandas as pd

from monitor.collectors.base import POWER_COLUMNS
from monitor.system.clock import Clock
from monitor.system.power import RaplMeter


class PowerHistory:
    """Session-scoped rolling window of watt samples (replaces the old
    concat(...).tail(20) logic in app.py)."""

    def __init__(self, limit: int = 20) -> None:
        self._limit = limit
        self._rows: list[dict] = []

    def add(self, watts: float | None, at: datetime) -> pd.DataFrame:
        if watts is not None:
            self._rows.append({"timestamp": at, "watts": watts})
            self._rows = self._rows[-self._limit :]
        return self.frame()

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(self._rows, columns=POWER_COLUMNS)


class PowerCollector:
    name = "power"

    def __init__(self, meter: RaplMeter, history: PowerHistory, clock: Clock) -> None:
        self._meter = meter
        self._history = history
        self._clock = clock

    def collect(self) -> pd.DataFrame:
        watts = self._meter.read_watts()
        return self._history.add(watts, self._clock.now())
