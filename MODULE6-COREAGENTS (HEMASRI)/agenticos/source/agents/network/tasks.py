"""
tasks.py
Business logic for the Network Agent: interface enumeration, throughput
counters, and an online/offline connectivity check, built on psutil plus
a raw-socket reachability probe.
"""

from __future__ import annotations

import logging
import socket
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import psutil

from .config import AgentConfig, DEFAULT_CONFIG


class NetworkAgentError(Exception):
    """Base exception for all Network Agent errors."""


class NetworkQueryError(NetworkAgentError):
    """Raised when network telemetry could not be read from the OS."""


@dataclass
class InterfaceInfo:
    name: str
    addresses: List[str]
    is_up: bool
    speed_mbps: Optional[int]

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "addresses": self.addresses,
            "is_up": self.is_up,
            "speed_mbps": self.speed_mbps,
        }


@dataclass
class NetworkStatus:
    is_online: bool
    interfaces: List[InterfaceInfo]
    bytes_sent: int
    bytes_recv: int

    def to_dict(self) -> Dict[str, object]:
        return {
            "is_online": self.is_online,
            "interfaces": [iface.to_dict() for iface in self.interfaces],
            "bytes_sent": self.bytes_sent,
            "bytes_recv": self.bytes_recv,
            "mb_sent": round(self.bytes_sent / (1024 ** 2), 2),
            "mb_recv": round(self.bytes_recv / (1024 ** 2), 2),
        }


class NetworkManager:
    """Reads live network telemetry and connectivity state for the current machine."""

    def __init__(self, config: AgentConfig = DEFAULT_CONFIG, logger: Optional[logging.Logger] = None) -> None:
        self.config = config
        self.logger = logger or logging.getLogger(config.agent_name)

    def check_connectivity(self) -> bool:
        """
        Attempt a raw TCP connect to a well-known host/port. This is a much
        more reliable "am I online" signal than checking interface state
        alone (a Wi-Fi adapter can be "up" with no internet route).
        """
        try:
            with socket.create_connection(
                (self.config.connectivity_host, self.config.connectivity_port),
                timeout=self.config.connectivity_timeout,
            ):
                return True
        except OSError as exc:
            self.logger.debug("Connectivity check failed: %s", exc)
            return False

    def list_interfaces(self) -> List[InterfaceInfo]:
        try:
            addrs = psutil.net_if_addrs()
            stats = psutil.net_if_stats()
        except Exception as exc:  # pragma: no cover - defensive, platform-dependent
            raise NetworkQueryError(f"Failed to enumerate interfaces: {exc}") from exc

        interfaces: List[InterfaceInfo] = []
        for name, addr_list in addrs.items():
            ip_addresses = [
                a.address for a in addr_list
                if a.family in (socket.AF_INET, socket.AF_INET6)
            ]
            stat = stats.get(name)
            interfaces.append(
                InterfaceInfo(
                    name=name,
                    addresses=ip_addresses,
                    is_up=bool(stat.isup) if stat else False,
                    speed_mbps=stat.speed if stat and stat.speed > 0 else None,
                )
            )
        return sorted(interfaces, key=lambda iface: iface.name)

    def get_status(self) -> NetworkStatus:
        """Return a full network status snapshot: connectivity + interfaces + throughput."""
        try:
            counters = psutil.net_io_counters()
            bytes_sent, bytes_recv = counters.bytes_sent, counters.bytes_recv
        except Exception as exc:  # pragma: no cover
            raise NetworkQueryError(f"Failed to read I/O counters: {exc}") from exc

        status = NetworkStatus(
            is_online=self.check_connectivity(),
            interfaces=self.list_interfaces(),
            bytes_sent=bytes_sent,
            bytes_recv=bytes_recv,
        )
        self.logger.info(
            "Network status: online=%s interfaces=%d sent=%dB recv=%dB",
            status.is_online, len(status.interfaces), bytes_sent, bytes_recv,
        )
        return status
