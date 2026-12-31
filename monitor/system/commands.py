from __future__ import annotations

import logging
import subprocess
from typing import Protocol

logger = logging.getLogger(__name__)


class CommandRunner(Protocol):
    """Boundary around subprocess execution (fake-able in tests)."""

    def run(self, argv: list[str]) -> list[str]:
        """Return stdout split into lines. Never raises for command failures."""
        ...


class SubprocessRunner:
    def __init__(self, timeout: float | None = 10.0) -> None:
        self._timeout = timeout

    def run(self, argv: list[str]) -> list[str]:
        if not argv:
            return []
        try:
            proc = subprocess.run(
                argv,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
                timeout=self._timeout,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            logger.warning("command failed to start %r: %s", argv, exc)
            return []

        if proc.returncode != 0:
            logger.warning(
                "%s exited with %s: %s",
                argv[0],
                proc.returncode,
                proc.stderr.strip(),
            )
        return proc.stdout.splitlines()
