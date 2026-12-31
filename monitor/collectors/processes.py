from __future__ import annotations

from datetime import datetime
from typing import Any

import pandas as pd
import psutil

from monitor.collectors.base import PROCESS_COLUMNS, empty_frame

# Attributes are fetched up front. NOTE: "cpu_percent" is intentionally NOT in
# this list — the ProcessSampler drives cpu_percent() itself so the first call
# (which returns 0.0) happens on a cached instance we keep for the next refresh.
_PROC_ATTRS = [
    "pid",
    "status",
    "name",
    "username",
    "memory_info",
    "create_time",
]


class ProcessSampler:
    """Owns the Process-instance cache. One instance lives in session state."""

    def __init__(self) -> None:
        # pid -> (psutil.Process, create_time)
        self._cache: dict[int, tuple[psutil.Process, float | None]] = {}

    @staticmethod
    def _mem_mb(info: dict[str, Any]) -> float | None:
        mem = info.get("memory_info")
        if mem is None:
            return None
        # process_iter may store the exception object itself when an attribute
        # could not be fetched (e.g. AccessDenied); never call .rss on that.
        rss = getattr(mem, "rss", None)
        if rss is None:
            return None
        return round(rss / (1024 * 1024), 2)

    @staticmethod
    def _start_time(info: dict[str, Any]) -> datetime | None:
        create_time = info.get("create_time")
        if not isinstance(create_time, (int, float)) or not create_time:
            return None
        try:
            return datetime.fromtimestamp(create_time)
        except (OverflowError, OSError, ValueError):
            return None

    def _row_from(self, info: dict[str, Any], cpu: float | None) -> dict[str, Any]:
        return {
            "pid": info.get("pid"),
            "status": info.get("status"),
            "name": info.get("name"),
            "user": info.get("username"),
            "cpu": cpu,
            "mem_mb": self._mem_mb(info),
            "start_time": self._start_time(info),
        }

    def sample(self) -> pd.DataFrame:
        rows: list[dict[str, Any]] = []
        alive: set[int] = set()

        for proc in psutil.process_iter(_PROC_ATTRS):
            info = proc.info
            pid = info.get("pid")
            if pid is None:
                continue
            alive.add(pid)
            create_time = info.get("create_time")

            cached = self._cache.get(pid)
            try:
                if cached is None or cached[1] != create_time:
                    # New process, or PID reused by a different process:
                    # prime the CPU counter on an instance we retain.
                    proc.cpu_percent(None)
                    self._cache[pid] = (proc, create_time)
                    cpu: float | None = 0.0
                else:
                    cached_proc = cached[0]
                    cpu = cached_proc.cpu_percent(None)
            except (psutil.Error, OSError):
                # Process vanished or is inaccessible between iteration and read.
                self._cache.pop(pid, None)
                cpu = None

            rows.append(self._row_from(info, cpu))

        # Drop processes that no longer exist to avoid an unbounded cache.
        for dead_pid in [pid for pid in self._cache if pid not in alive]:
            self._cache.pop(dead_pid, None)

        if not rows:
            return empty_frame(PROCESS_COLUMNS)
        return pd.DataFrame(rows, columns=PROCESS_COLUMNS)


class ProcessCollector:
    name = "processes"

    def __init__(self, sampler: ProcessSampler) -> None:
        self._sampler = sampler

    def collect(self) -> pd.DataFrame:
        try:
            return self._sampler.sample()
        except (psutil.Error, OSError):
            # Last-resort guard so the dashboard still renders other panels.
            return empty_frame(PROCESS_COLUMNS)
