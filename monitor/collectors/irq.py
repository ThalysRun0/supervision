from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import pandas as pd

from monitor.collectors.base import IRQ_FIXED_COLUMNS, empty_frame
from monitor.system.clock import Clock

_NUMBERED_IRQ_RE = re.compile(r"^\s*\d+:")


def parse_interrupts(text: str, now: datetime) -> pd.DataFrame:
    """Parse /proc/interrupts content into one row per numbered IRQ line.

    Pure function: pass file text (or a test fixture) and a timestamp.
    """
    lines = text.splitlines()
    if not lines:
        return empty_frame(IRQ_FIXED_COLUMNS)

    num_cpus = len(lines[0].split())
    cpu_cols = [f"CPU{i}" for i in range(num_cpus)]
    rows: list[dict] = []

    for line in lines[1:]:
        # Skip non-numbered summary lines (NMI, LOC, etc.).
        if not _NUMBERED_IRQ_RE.match(line):
            continue

        parts = line.split()
        irq = parts[0].strip(":")
        cpu_tokens = parts[1 : 1 + num_cpus]
        counts = [int(token) if token.isdigit() else 0 for token in cpu_tokens]
        device = " ".join(parts[1 + num_cpus :])

        row: dict = {
            "timestamp": now,
            "irq": irq,
            "device": device,
            "num_cpu": num_cpus,
        }
        for i in range(num_cpus):
            row[f"CPU{i}"] = counts[i] if i < len(counts) else 0
        rows.append(row)

    columns = ["timestamp", "irq", "device", *cpu_cols, "num_cpu"]
    return pd.DataFrame(rows, columns=columns)


class IrqCollector:
    name = "irq"

    def __init__(self, clock: Clock, path: str | Path = "/proc/interrupts") -> None:
        self._clock = clock
        self._path = Path(path)

    def collect(self) -> pd.DataFrame:
        try:
            text = self._path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return empty_frame(IRQ_FIXED_COLUMNS)
        return parse_interrupts(text, self._clock.now())
