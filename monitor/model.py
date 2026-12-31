from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import pandas as pd


@dataclass
class Snapshot:
    """One coherent collection of all signals at a point in time."""

    collected_at: datetime
    events: pd.DataFrame
    connections: pd.DataFrame
    processes: pd.DataFrame
    irqs: pd.DataFrame
    power: pd.DataFrame
