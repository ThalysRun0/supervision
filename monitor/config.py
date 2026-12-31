from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.yaml"


class ConfigError(ValueError):
    """Raised when config.yaml is missing required keys or has invalid values."""


@dataclass(frozen=True)
class AppConfig:
    log_sources: list[str]
    keywords: list[str]
    protocols: dict[str, int]
    interfaces: list[str]
    journalctl_lines: int = 1000
    power_history: int = 20
    irq_top_n: int = 10
    proc_threshold_default: int = 50
    refresh_minutes_default: int = 5


def _require(d: dict[str, Any], key: str) -> Any:
    if key not in d:
        raise ConfigError(f"config.yaml is missing required key: {key!r}")
    return d[key]


def _as_str_list(value: Any, key: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
        raise ConfigError(f"config.yaml: {key!r} must be a list of strings")
    return list(value)


def _as_int(value: Any, key: str, *, minimum: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"config.yaml: {key!r} must be an integer")
    if value < minimum:
        raise ConfigError(f"config.yaml: {key!r} must be >= {minimum}")
    return value


def load_config(path: str | Path | None = None) -> AppConfig:
    config_path = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    if not config_path.exists():
        raise ConfigError(f"Configuration file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}

    if not isinstance(raw, dict):
        raise ConfigError("config.yaml must contain a YAML mapping at the top level")

    log_sources = _as_str_list(_require(raw, "log_sources"), "log_sources")
    keywords = _as_str_list(_require(raw, "keywords"), "keywords")

    networks = _require(raw, "networks")
    if not isinstance(networks, dict):
        raise ConfigError("config.yaml: 'networks' must be a mapping")

    protocols_raw = _require(networks, "protocols")
    if not isinstance(protocols_raw, dict) or not all(
        isinstance(k, str) and isinstance(v, int) and not isinstance(v, bool)
        for k, v in protocols_raw.items()
    ):
        raise ConfigError("config.yaml: networks.protocols must be a str -> int mapping")
    protocols = dict(protocols_raw)

    interfaces = _as_str_list(_require(networks, "interfaces"), "networks.interfaces")

    journalctl_lines = _as_int(raw.get("journalctl_lines", 1000), "journalctl_lines")

    # Optional UI/tuning keys (absent in the current config.yaml -> defaults).
    ui = raw.get("ui", {}) or {}
    if not isinstance(ui, dict):
        raise ConfigError("config.yaml: 'ui' must be a mapping when present")

    return AppConfig(
        log_sources=log_sources,
        keywords=keywords,
        protocols=protocols,
        interfaces=interfaces,
        journalctl_lines=journalctl_lines,
        power_history=_as_int(ui.get("power_history", 20), "ui.power_history"),
        irq_top_n=_as_int(ui.get("irq_top_n", 10), "ui.irq_top_n"),
        proc_threshold_default=_as_int(
            ui.get("proc_threshold_default", 50), "ui.proc_threshold_default", minimum=0
        ),
        refresh_minutes_default=_as_int(
            ui.get("refresh_minutes_default", 5),
            "ui.refresh_minutes_default",
            minimum=0,
        ),
    )
