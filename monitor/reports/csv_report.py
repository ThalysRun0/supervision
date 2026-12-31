from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LOGS_DIR = PROJECT_ROOT / "logs"

# rapport_YYYYMMDD_HHMMSS.csv
REPORT_NAME_RE = re.compile(r"^rapport_\d{8}_\d{6}\.csv$")

# Spreadsheet formula triggers.
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


class ReportError(ValueError):
    """Raised when a report name/path is invalid or escapes the logs directory."""


def ensure_logs_dir(logs_dir: Path | str | None = None) -> Path:
    path = Path(logs_dir) if logs_dir is not None else DEFAULT_LOGS_DIR
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    # mkdir(mode=...) only applies to newly created dirs; tighten an existing one.
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
    return path.resolve()


def sanitize_cell(value: object) -> object:
    """Prefix formula-leading strings so Excel/LibreOffice treat them as text."""
    if isinstance(value, str) and value.startswith(_FORMULA_PREFIXES):
        return "'" + value
    return value


def _sanitize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    safe = df.copy()
    for column in safe.select_dtypes(include=["object", "string"]).columns:
        safe[column] = safe[column].map(sanitize_cell)
    return safe


def report_filename(timestamp: datetime | None = None) -> str:
    timestamp = timestamp or datetime.now()
    return f"rapport_{timestamp.strftime('%Y%m%d_%H%M%S')}.csv"


def save_events_report(
    events: pd.DataFrame,
    *,
    logs_dir: Path | str | None = None,
    timestamp: datetime | None = None,
) -> Path:
    """Persist the events frame as a hardened CSV. Returns the absolute path."""
    directory = ensure_logs_dir(logs_dir)
    filename = report_filename(timestamp)
    path = directory / filename

    safe = _sanitize_dataframe(events)
    if "timestamp" in safe.columns:
        safe = safe.sort_values("timestamp")

    # os.open with 0o600 guarantees owner-only read/write regardless of umask
    # for the permission bits that matter (0600 has no group/other bits).
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as handle:
        safe.to_csv(handle, index=False)

    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path


def list_reports(logs_dir: Path | str | None = None) -> list[str]:
    """Report filenames, newest first. Only well-formed names are returned."""
    directory = ensure_logs_dir(logs_dir)
    if not directory.exists():
        return []
    names = [
        entry.name
        for entry in directory.iterdir()
        if entry.is_file() and REPORT_NAME_RE.fullmatch(entry.name)
    ]
    return sorted(names, reverse=True)


def resolve_report(name: str, logs_dir: Path | str | None = None) -> Path:
    """Validate `name` and ensure the resolved file stays inside logs/."""
    if not isinstance(name, str) or not REPORT_NAME_RE.fullmatch(name):
        raise ReportError(f"Invalid report filename: {name!r}")

    directory = ensure_logs_dir(logs_dir)
    path = (directory / name).resolve()

    if not path.is_relative_to(directory):
        raise ReportError(f"Report path escapes the logs directory: {name!r}")
    if not path.is_file():
        raise ReportError(f"Report not found: {name!r}")
    return path


def load_report(name: str, logs_dir: Path | str | None = None) -> pd.DataFrame:
    path = resolve_report(name, logs_dir)
    return pd.read_csv(path, parse_dates=["timestamp"])
