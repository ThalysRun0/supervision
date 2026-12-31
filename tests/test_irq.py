from datetime import datetime
from pathlib import Path

from monitor.collectors.irq import parse_interrupts

FIXTURE = Path(__file__).parent / "fixtures" / "interrupts.txt"


def test_parse_interrupts_skips_summary_lines():
    df = parse_interrupts(FIXTURE.read_text(), datetime(2026, 1, 1))
    assert list(df["irq"]) == ["0", "1", "42"]
    assert {"CPU0", "CPU1", "device", "num_cpu"} <= set(df.columns)
    assert int(df["num_cpu"].iloc[0]) == 2


def test_busiest_irq_is_ranked_first():
    df = parse_interrupts(FIXTURE.read_text(), datetime(2026, 1, 1))
    cpu_cols = [c for c in df.columns if c.startswith("CPU")]
    totals = df[cpu_cols].sum(axis=1)
    assert df.loc[totals.idxmax(), "irq"] == "42"


def test_empty_text_returns_columned_frame():
    df = parse_interrupts("", datetime(2026, 1, 1))
    assert df.empty
