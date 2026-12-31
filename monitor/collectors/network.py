from __future__ import annotations

import socket
from collections.abc import Callable

import pandas as pd
import psutil

from monitor.collectors.base import CONNECTION_COLUMNS, empty_frame
from monitor.config import AppConfig
from monitor.system.clock import Clock


def build_ip_interface_map(
    net_if_addrs: Callable[[], dict] | None = None,
) -> dict[str, str]:
    """Map every assigned IPv4 address to its interface name, once."""
    net_if_addrs = net_if_addrs or psutil.net_if_addrs
    mapping: dict[str, str] = {}
    for iface, addrs in net_if_addrs().items():
        for addr in addrs:
            if addr.family == socket.AF_INET and getattr(addr, "address", None):
                mapping[addr.address] = iface
    return mapping


def _protocol_for_port(port: int | None, protocols: dict[str, int]) -> str:
    if port is None:
        return "unknown"
    for name, known_port in protocols.items():
        if port == known_port:
            return name
    return "unknown"


class NetworkCollector:
    name = "network"

    def __init__(
        self,
        cfg: AppConfig,
        clock: Clock,
        *,
        net_connections: Callable | None = None,
        net_if_addrs: Callable | None = None,
    ) -> None:
        self._cfg = cfg
        self._clock = clock
        self._net_connections = net_connections or psutil.net_connections
        self._net_if_addrs = net_if_addrs or psutil.net_if_addrs

    def collect(self) -> pd.DataFrame:
        try:
            connections = self._net_connections(kind="inet")
        except (psutil.AccessDenied, OSError):
            return empty_frame(CONNECTION_COLUMNS)

        ip_to_iface = build_ip_interface_map(self._net_if_addrs)
        now = self._clock.now()
        rows: list[dict] = []

        for conn in connections:
            laddr = getattr(conn, "laddr", None)
            if not laddr:
                continue

            local_ip = str(getattr(laddr, "ip", "") or "")
            local_port = getattr(laddr, "port", None)
            raddr = getattr(conn, "raddr", None)

            rows.append(
                {
                    "timestamp": now,
                    "protocol": _protocol_for_port(local_port, self._cfg.protocols),
                    "local_ip": local_ip,
                    "local_port": str(local_port) if local_port is not None else "",
                    "remote_ip": str(raddr.ip) if raddr else "",
                    "remote_port": str(raddr.port) if raddr else "",
                    "interface": ip_to_iface.get(local_ip, "other"),
                    "pid": conn.pid,
                    "status": conn.status,
                }
            )

        return pd.DataFrame(rows, columns=CONNECTION_COLUMNS)
