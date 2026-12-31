from __future__ import annotations

import re

import pandas as pd


def filter_events(
    events: pd.DataFrame,
    sources: list[str] | None = None,
    keywords: list[str] | None = None,
) -> pd.DataFrame:
    """Apply source and keyword filters to the events frame.

    - Missing/empty frame is returned unchanged (empty).
    - Keywords are regex-escaped; an empty keyword list means "no keyword filter".
    - Matching is case-insensitive, as in the original UI.
    """
    if events is None or events.empty or "message" not in events.columns:
        return events if events is not None else pd.DataFrame()

    filtered = events

    if sources and "source" in filtered.columns:
        filtered = filtered[filtered["source"].isin(sources)]

    if keywords:
        pattern = re.compile("|".join(re.escape(k) for k in keywords), re.IGNORECASE)
        filtered = filtered[
            filtered["message"].str.contains(pattern, na=False, regex=True)
        ]

    return filtered
