from __future__ import annotations

import logging

from monitor.collectors.base import (
    CONNECTION_COLUMNS,
    EVENT_COLUMNS,
    IRQ_FIXED_COLUMNS,
    POWER_COLUMNS,
    PROCESS_COLUMNS,
    empty_frame,
)
from monitor.collectors.irq import IrqCollector
from monitor.collectors.logs import LogCollector
from monitor.collectors.network import NetworkCollector
from monitor.collectors.power import PowerCollector
from monitor.collectors.processes import ProcessCollector
from monitor.config import AppConfig
from monitor.model import Snapshot
from monitor.runtime import Services

logger = logging.getLogger(__name__)


def _safe(name: str, fn, columns: list[str]):
    """Isolate one collector failure so the dashboard still renders the others."""
    try:
        return fn()
    except Exception:  # noqa: BLE001 - boundary: log and degrade to an empty frame
        logger.exception("collector %r failed", name)
        return empty_frame(columns)


def refresh_all(cfg: AppConfig, services: Services) -> Snapshot:
    events = _safe(
        "logs",
        lambda: LogCollector(cfg, services.runner, services.clock).collect(),
        EVENT_COLUMNS,
    )
    connections = _safe(
        "network",
        lambda: NetworkCollector(cfg, services.clock).collect(),
        CONNECTION_COLUMNS,
    )
    processes = _safe(
        "processes",
        lambda: ProcessCollector(services.sampler).collect(),
        PROCESS_COLUMNS,
    )
    irqs = _safe(
        "irq",
        lambda: IrqCollector(services.clock).collect(),
        IRQ_FIXED_COLUMNS,
    )
    power = _safe(
        "power",
        lambda: PowerCollector(
            services.meter, services.power_history, services.clock
        ).collect(),
        POWER_COLUMNS,
    )

    return Snapshot(
        collected_at=services.clock.now(),
        events=events,
        connections=connections,
        processes=processes,
        irqs=irqs,
        power=power,
    )
