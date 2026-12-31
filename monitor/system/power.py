from __future__ import annotations

import os
from pathlib import Path

from monitor.system.clock import Clock
from monitor.system.commands import CommandRunner

# Installed by the P0 security step (10-security-p0.md).
INSTALLED_HELPER = "/usr/local/sbin/supervision-energy-uj"
# Dev fallback: the repo copy, invoked by absolute path (matches the current
# README sudoers rule until the root-owned helper is installed).
REPO_HELPER = Path(__file__).resolve().parents[2] / "read_power.sh"


class RaplEnergyReader:
    """Reads the RAPL energy counter (microjoules) through the privileged helper."""

    def __init__(self, runner: CommandRunner, helper_path: str | None = None) -> None:
        self._runner = runner
        self._helper = helper_path or self._resolve_helper()

    @staticmethod
    def _resolve_helper() -> str:
        env_path = os.environ.get("SUPERVISION_POWER_HELPER")
        if env_path:
            return env_path
        if Path(INSTALLED_HELPER).exists():
            return INSTALLED_HELPER
        return str(REPO_HELPER)

    def read_uj(self) -> int | None:
        # `-n` makes sudo fail instead of prompting (Streamlit has no TTY).
        lines = self._runner.run(["sudo", "-n", self._helper])
        for line in lines:
            token = line.strip()
            if token.isdigit():
                return int(token)
        return None


class RaplMeter:
    """Converts cumulative microjoule readings into average watts.

    The first sample performs one short two-read delta (`prime_seconds`) so the
    dashboard shows a value immediately. Every later sample diffs against the
    previous reading and the elapsed wall time between refreshes — no blocking
    sleep on ordinary reruns.
    """

    def __init__(
        self,
        reader: RaplEnergyReader,
        clock: Clock,
        prime_seconds: float = 0.5,
    ) -> None:
        self._reader = reader
        self._clock = clock
        self._prime_seconds = prime_seconds
        self._previous: tuple[int, float] | None = None  # (energy_uj, monotonic_s)

    def read_watts(self) -> float | None:
        energy = self._reader.read_uj()
        now = self._clock.monotonic()
        if energy is None:
            return None

        if self._previous is None:
            if self._prime_seconds > 0:
                self._clock.sleep(self._prime_seconds)
                energy2 = self._reader.read_uj()
                now2 = self._clock.monotonic()
                if energy2 is not None and energy2 >= energy and now2 > now:
                    watts = (energy2 - energy) / 1_000_000.0 / (now2 - now)
                    self._previous = (energy2, now2)
                    return round(watts, 2)
            self._previous = (energy, now)
            return None

        energy0, time0 = self._previous
        self._previous = (energy, now)

        # Counter reset/wrap or clock anomaly: re-baseline rather than report garbage.
        if energy < energy0 or now <= time0:
            return None

        watts = (energy - energy0) / 1_000_000.0 / (now - time0)
        return round(watts, 2)
