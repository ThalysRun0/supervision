from datetime import datetime
from pathlib import Path

from monitor.collectors.logs import parse_logs, parse_syslog_timestamp

FIXTURE = Path(__file__).parent / "fixtures" / "journal_sample.txt"


class FixedClock:
    def now(self):
        return datetime(2026, 5, 27, 12, 45, 0)


def test_keyword_filter_and_timestamp_parse():
    lines = FIXTURE.read_text().splitlines()
    df = parse_logs(lines, "journalctl", ["error", "fail", "reset"], FixedClock())

    assert len(df) == 2
    assert list(df.columns) == ["timestamp", "source", "message"]
    first = df.iloc[0]
    assert first["source"] == "journalctl"
    assert first["timestamp"] == datetime(2026, 5, 27, 12, 40, 39)


def test_empty_keywords_keep_all_lines():
    lines = FIXTURE.read_text().splitlines()
    df = parse_logs(lines, "journalctl", [], FixedClock())
    assert len(df) == 4


def test_naive_iso_timestamp_parsed_exactly():
    line = "2026-12-29T22:00:50.597820 host kernel: something"
    ts = parse_syslog_timestamp(line, FixedClock())
    assert ts == datetime(2026, 12, 29, 22, 0, 50, 597820)


def test_iso_offset_preserves_instant_as_naive_local():
    line = "2026-12-29T22:00:50.597820+01:00 host kernel: something"
    ts = parse_syslog_timestamp(line, FixedClock())

    # The app uses naive local timestamps; re-attach the host zone and compare
    # the absolute instant so the assertion is independent of the CI timezone.
    assert ts.tzinfo is None
    local_tz = datetime.now().astimezone().tzinfo
    expected = datetime.fromisoformat("2026-12-29T22:00:50.597820+01:00")
    assert ts.replace(tzinfo=local_tz) == expected


def test_unrecognized_timestamp_falls_back_to_clock():
    ts = parse_syslog_timestamp("no date here", FixedClock())
    assert ts == datetime(2026, 5, 27, 12, 45, 0)
