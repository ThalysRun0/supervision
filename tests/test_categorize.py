from datetime import datetime, timedelta

import pandas as pd

from monitor.analysis.categorize import add_categories, categorize_process

NOW = datetime(2026, 1, 1)


def test_zombie_old_heavy_connected_process():
    row = pd.Series(
        {
            "pid": 7,
            "status": "zombie",
            "name": "bad",
            "user": "u",
            "cpu": 90.0,
            "mem_mb": 9000.0,
            "start_time": NOW - timedelta(hours=30),
        }
    )
    cats = categorize_process(row, {7}, 50, 16000.0, now=NOW)
    assert "🧟 zombie" in cats
    assert "⏳ old" in cats
    assert "🔥 intensive CPU" in cats
    assert "🔥 intensive RAM" in cats
    assert "🌍 connected" in cats


def test_sleeping_fresh_idle_process_has_no_alert_tags():
    row = pd.Series(
        {
            "pid": 8,
            "status": "sleeping",
            "name": "ok",
            "user": "u",
            "cpu": 1.0,
            "mem_mb": 100.0,
            "start_time": NOW - timedelta(minutes=5),
        }
    )
    cats = categorize_process(row, set(), 50, 16000.0, now=NOW)
    assert cats == ["⏸️ standby"]


def test_add_categories_is_safe_on_empty_frame():
    out = add_categories(pd.DataFrame(), set(), 50, 16000.0)
    assert "category" in out.columns
    assert out.empty
