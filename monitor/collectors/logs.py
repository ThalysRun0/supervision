from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol

import pandas as pd

from monitor.collectors.base import EVENT_COLUMNS, empty_frame
from monitor.config import AppConfig
from monitor.system.clock import Clock
from monitor.system.commands import CommandRunner

# Matches the syslog-style stamp inside journalctl lines and `dmesg -T` output,
# e.g. "May 27 12:40:39".
SYSLOG_TS_RE = re.compile(r"(\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})")
SYSLOG_TS_FMT = "%b %d %H:%M:%S"


class LogSource(Protocol):
    """A named origin of kernel/system log lines."""

    name: str

    def read(self, cfg: AppConfig, runner: CommandRunner) -> tuple[str, list[str]]:
        """Return (label_to_store, raw_lines). The label may differ from name
        when a source falls back to another file (dmesg -> kern.log)."""
        ...


class KernLogSource:
    """Fallback reader for /var/log/kern.log when dmesg is restricted."""

    name = "kern.log"
    PATH = Path("/var/log/kern.log")

    def read(self, cfg: AppConfig, runner: CommandRunner) -> tuple[str, list[str]]:
        if not self.PATH.exists():
            return self.name, []
        try:
            return self.name, self.PATH.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return self.name, []


class DmesgSource:
    """dmesg reader that falls back to kern.log when the ring buffer is unavailable."""

    name = "dmesg"

    def __init__(self, fallback: KernLogSource | None = None) -> None:
        self._fallback = fallback or KernLogSource()

    def read(self, cfg: AppConfig, runner: CommandRunner) -> tuple[str, list[str]]:
        # `-T` emits human-readable "Mon DD HH:MM:SS" stamps that SYSLOG_TS_RE parses.
        lines = runner.run(["dmesg", "--color=never", "-T"])
        if lines:
            return "dmesg", lines
        return self._fallback.read(cfg, runner)


class JournalctlSource:
    name = "journalctl"

    def read(self, cfg: AppConfig, runner: CommandRunner) -> tuple[str, list[str]]:
        lines = cfg.journalctl_lines
        return "journalctl", runner.run(
            ["journalctl", "-k", "-n", str(lines), "--no-pager"]
        )


def build_log_sources() -> dict[str, LogSource]:
    """Registry. Add new sources here (or via an entry point) without touching
    the collection loop."""
    return {
        "dmesg": DmesgSource(),
        "journalctl": JournalctlSource(),
        "kern.log": KernLogSource(),
    }


def parse_syslog_timestamp(line: str, clock: Clock) -> datetime:
    """Extract the syslog stamp; fall back to 'now'. Corrects a naive year
    rollover (a December line read in January)."""
    match = SYSLOG_TS_RE.search(line)
    if match:
        try:
            parsed = datetime.strptime(match.group(1), SYSLOG_TS_FMT)
            now = clock.now()
            parsed = parsed.replace(year=now.year)
            # If the stamp is far in the future, it is almost certainly last year's.
            if parsed - now > timedelta(days=2):
                parsed = parsed.replace(year=now.year - 1)
            return parsed
        except ValueError:
            pass
    return clock.now()


def parse_logs(
    lines: list[str],
    source: str,
    keywords: list[str],
    clock: Clock,
) -> pd.DataFrame:
    """Filter raw log lines by keywords and attach parsed timestamps.

    Pure apart from the supplied Clock. An empty keyword list keeps every line
    (matching the old behavior of an empty alternation).
    """
    if keywords:
        pattern = re.compile("|".join(re.escape(k) for k in keywords), re.IGNORECASE)
    else:
        pattern = None

    rows: list[dict] = []
    for line in lines:
        if pattern is not None and not pattern.search(line):
            continue
        rows.append(
            {
                "timestamp": parse_syslog_timestamp(line, clock),
                "source": source,
                "message": line,
            }
        )
    return pd.DataFrame(rows, columns=EVENT_COLUMNS)


class LogCollector:
    name = "logs"

    def __init__(
        self,
        cfg: AppConfig,
        runner: CommandRunner,
        clock: Clock,
        sources: dict[str, LogSource] | None = None,
    ) -> None:
        self._cfg = cfg
        self._runner = runner
        self._clock = clock
        self._sources = sources if sources is not None else build_log_sources()

    def collect(self) -> pd.DataFrame:
        frames: list[pd.DataFrame] = []
        for source_name in self._cfg.log_sources:
            source = self._sources.get(source_name)
            if source is None:
                # Unknown config source: skip rather than crash.
                continue
            label, lines = source.read(self._cfg, self._runner)
            frames.append(parse_logs(lines, label, self._cfg.keywords, self._clock))

        if not frames:
            return empty_frame(EVENT_COLUMNS)
        return pd.concat(frames, ignore_index=True)
