import os
from datetime import datetime

import pandas as pd
import pytest

from monitor.reports.csv_report import (
    ReportError,
    list_reports,
    load_report,
    resolve_report,
    sanitize_cell,
    save_events_report,
)


def _events():
    return pd.DataFrame(
        [
            {
                "timestamp": pd.Timestamp("2026-01-01 10:00:00"),
                "source": "dmesg",
                "message": "=1+1 cmd",
            },
            {
                "timestamp": pd.Timestamp("2026-01-01 10:01:00"),
                "source": "dmesg",
                "message": "normal",
            },
        ]
    )


def test_save_sets_0600_and_sanitizes(tmp_path):
    path = save_events_report(
        _events(), logs_dir=tmp_path, timestamp=datetime(2026, 1, 1, 12, 0, 0)
    )
    assert (os.stat(path).st_mode & 0o777) == 0o600
    assert "'=1+1" in path.read_text()


def test_list_and_load_roundtrip(tmp_path):
    save_events_report(_events(), logs_dir=tmp_path, timestamp=datetime(2026, 1, 1, 12, 0, 0))
    names = list_reports(tmp_path)
    assert names == ["rapport_20260101_120000.csv"]
    loaded = load_report(names[0], logs_dir=tmp_path)
    assert len(loaded) == 2
    assert str(loaded["timestamp"].dtype).startswith("datetime64")


@pytest.mark.parametrize(
    "bad",
    [
        "../etc/passwd",
        "rapport_x.csv",
        "rapport_20260101_120000.csv/../../x",
        "/etc/passwd",
        "",
    ],
)
def test_resolve_rejects_invalid_names(tmp_path, bad):
    with pytest.raises(ReportError):
        resolve_report(bad, logs_dir=tmp_path)


def test_sanitize_plain_value_unchanged():
    assert sanitize_cell("hello") == "hello"
    assert sanitize_cell(123) == 123
