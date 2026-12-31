from __future__ import annotations

from dataclasses import dataclass

from monitor.collectors.power import PowerHistory
from monitor.collectors.processes import ProcessSampler
from monitor.config import AppConfig
from monitor.system.clock import Clock, SystemClock
from monitor.system.commands import CommandRunner, SubprocessRunner
from monitor.system.power import RaplEnergyReader, RaplMeter


@dataclass
class Services:
    runner: CommandRunner
    clock: Clock
    meter: RaplMeter
    sampler: ProcessSampler
    power_history: PowerHistory


def build_services(cfg: AppConfig) -> Services:
    clock: Clock = SystemClock()
    runner: CommandRunner = SubprocessRunner()
    reader = RaplEnergyReader(runner)
    meter = RaplMeter(reader, clock, prime_seconds=0.5)
    sampler = ProcessSampler()
    history = PowerHistory(limit=cfg.power_history)
    return Services(
        runner=runner,
        clock=clock,
        meter=meter,
        sampler=sampler,
        power_history=history,
    )
