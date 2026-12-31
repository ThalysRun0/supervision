from __future__ import annotations

import math
from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import Any

import pandas as pd
import psutil


# Resolve status constants defensively (some exist only on certain kernels).
def _statuses(*names: str) -> set[str]:
    return {s for name in names if (s := getattr(psutil, name, None)) is not None}


ZOMBIE_STATUSES = _statuses("STATUS_ZOMBIE")
BLOCKED_STATUSES = _statuses(
    "STATUS_STOPPED",
    "STATUS_DEAD",
    "STATUS_LOCKED",
    "STATUS_WAITING",
    "STATUS_TRACING_STOP",
)
STANDBY_STATUSES = _statuses(
    "STATUS_SLEEPING",
    "STATUS_IDLE",
    "STATUS_DISK_SLEEP",
    "STATUS_WAKING",
)

OLD_PROCESS_AGE = timedelta(hours=24)


def _as_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(number) else number


def _pid(value: Any) -> int | None:
    number = _as_float(value)
    if number is None:
        return None
    return int(number)


def categorize_process(
    row: pd.Series | dict,
    connected_pids: set[int],
    threshold: float,
    total_mem_mb: float,
    now: datetime | None = None,
) -> list[str]:
    """Return the emoji category tags for one process row.

    Pure: memory total and connected-PID set are supplied by the caller instead
    of being recomputed for every row.
    """
    now = now or datetime.now()
    categories: list[str] = []

    status = row.get("status") if hasattr(row, "get") else row["status"]

    if status in ZOMBIE_STATUSES:
        categories.append("🧟 zombie")
    elif status in BLOCKED_STATUSES:
        categories.append("⛔ blocked")
    elif status in STANDBY_STATUSES:
        categories.append("⏸️ standby")

    start_time = row.get("start_time") if hasattr(row, "get") else row["start_time"]
    if isinstance(start_time, datetime) and (now - start_time) > OLD_PROCESS_AGE:
        categories.append("⏳ old")

    cpu = _as_float(row.get("cpu"))
    if cpu is not None and cpu > threshold:
        categories.append("🔥 intensive CPU")

    mem_mb = _as_float(row.get("mem_mb"))
    mem_limit_mb = total_mem_mb * (threshold / 100.0)
    if mem_mb is not None and mem_mb > mem_limit_mb:
        categories.append("🔥 intensive RAM")

    pid = _pid(row.get("pid"))
    if pid is not None and pid in connected_pids:
        categories.append("🌍 connected")

    return categories


def add_categories(
    processes: pd.DataFrame,
    connected_pids: Iterable[int],
    threshold: float,
    total_mem_mb: float,
    now: datetime | None = None,
) -> pd.DataFrame:
    """Return a copy of `processes` with a `category` list column added."""
    result = processes.copy()
    pid_set = {int(p) for p in connected_pids if pd.notna(p)}
    if result.empty:
        result["category"] = pd.Series(dtype="object")
        return result

    result["category"] = result.apply(
        lambda row: categorize_process(row, pid_set, threshold, total_mem_mb, now=now),
        axis=1,
    )
    return result
