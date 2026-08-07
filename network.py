"""
Module 4 - Resource Monitor
File: network.py

Responsibility:
    Monitor network activity for AgenticOS.

Day 2 Scope (per Sprint Plan):
    - Bytes/packets sent & received (cumulative + per interface)
    - Live upload/download speed (computed over a sample interval)
    - Active interface status
"""

import psutil
import time


class NetworkMonitor:
    """Collects real-time network usage metrics for AgenticOS."""

    def __init__(self, sample_interval: float = 1.0):
        """
        Args:
            sample_interval: seconds to sample throughput speed over.
        """
        self.sample_interval = sample_interval

    @staticmethod
    def _bytes_to_mb(value_bytes: int) -> float:
        return round(value_bytes / (1024 ** 2), 2)

    def get_io_counters(self) -> dict:
        """Cumulative network I/O counters since boot (all interfaces combined)."""
        io = psutil.net_io_counters()
        return {
            "sent_mb": self._bytes_to_mb(io.bytes_sent),
            "recv_mb": self._bytes_to_mb(io.bytes_recv),
            "packets_sent": io.packets_sent,
            "packets_recv": io.packets_recv,
            "errors_in": io.errin,
            "errors_out": io.errout,
        }

    def get_per_interface_status(self) -> dict:
        """Up/down status and speed (Mbps link speed) for each network interface."""
        stats = psutil.net_if_stats()
        result = {}
        for name, s in stats.items():
            result[name] = {
                "is_up": s.isup,
                "link_speed_mbps": s.speed,  # 0 if unknown
            }
        return result

    def get_throughput_mbps(self) -> dict:
        """
        Upload/download speed (Mbps) measured over `sample_interval` seconds.
        (Blocking call — takes `sample_interval` seconds to return.)
        """
        start = psutil.net_io_counters()
        time.sleep(self.sample_interval)
        end = psutil.net_io_counters()

        # Convert bytes/sec -> megabits/sec (x8 bits, /1_000_000)
        upload_mbps = ((end.bytes_sent - start.bytes_sent) * 8 / 1_000_000) / self.sample_interval
        download_mbps = ((end.bytes_recv - start.bytes_recv) * 8 / 1_000_000) / self.sample_interval

        return {
            "upload_mbps": round(upload_mbps, 2),
            "download_mbps": round(download_mbps, 2),
        }

    def get_snapshot(self, include_speed: bool = True) -> dict:
        """
        Single combined snapshot of all network metrics.
        Set include_speed=False for a fast, non-blocking read.
        """
        snapshot = {
            "io_counters": self.get_io_counters(),
            "interfaces": self.get_per_interface_status(),
            "timestamp": time.time(),
        }
        if include_speed:
            snapshot["throughput"] = self.get_throughput_mbps()
        return snapshot


if __name__ == "__main__":
    monitor = NetworkMonitor(sample_interval=1.0)
    print("[Module 4] Network Monitor — Day 2 Test")
    print(monitor.get_snapshot())