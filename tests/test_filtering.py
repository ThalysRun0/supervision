from datetime import datetime

import pandas as pd

from monitor.analysis.filtering import filter_events


def _events():
    ts = datetime(2026, 1, 1)
    return pd.DataFrame(
        [
            {"timestamp": ts, "source": "dmesg", "message": "CPU error"},
            {"timestamp": ts, "source": "journalctl", "message": "all good"},
            {"timestamp": ts, "source": "dmesg", "message": "WARN reset"},
        ]
    )


def test_filter_by_source_and_keywords():
    out = filter_events(_events(), ["dmesg"], ["error", "warn"])
    assert len(out) == 2


def test_no_keywords_means_no_keyword_filter():
    out = filter_events(_events(), None, [])
    assert len(out) == 3


def test_empty_frame_safe():
    assert filter_events(pd.DataFrame(), ["a"], ["b"]).empty
