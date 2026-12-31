from __future__ import annotations

from typing import Protocol

import pandas as pd

EVENT_COLUMNS = ["timestamp", "source", "message"]
CONNECTION_COLUMNS = [
    "timestamp",
    "protocol",
    "local_ip",
    "local_port",
    "remote_ip",
    "remote_port",
    "interface",
    "pid",
    "status",
]
PROCESS_COLUMNS = ["pid", "status", "name", "user", "cpu", "mem_mb", "start_time"]
POWER_COLUMNS = ["timestamp", "watts"]
IRQ_FIXED_COLUMNS = ["timestamp", "irq", "device", "num_cpu"]


class Collector(Protocol):
    name: str

    def collect(self) -> pd.DataFrame:
        """Return a DataFrame; on failure return an empty frame with known columns."""
        ...


def empty_frame(columns: list[str]) -> pd.DataFrame:
    """Empty DataFrame that still carries the expected column names."""
    return pd.DataFrame({col: pd.Series(dtype="object") for col in columns})
