import socket
from types import SimpleNamespace

from monitor.collectors.network import build_ip_interface_map


def test_ip_to_interface_map():
    addrs = {
        "lo": [SimpleNamespace(family=socket.AF_INET, address="127.0.0.1")],
        "eth0": [SimpleNamespace(family=socket.AF_INET, address="10.0.0.5")],
    }
    mapping = build_ip_interface_map(lambda: addrs)
    assert mapping == {"127.0.0.1": "lo", "10.0.0.5": "eth0"}
