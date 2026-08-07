"""
Module 4 - Resource Monitor
File: disk.py

Responsibility:
    Monitor disk usage and I/O activity for AgenticOS.

Day 2 Scope (per Sprint Plan):
    - Per-partition usage (total/used/free/percent)
    - Disk I/O: read/write bytes and counts
    - Read/write speed (computed over a sample interval)
"""

import psutil
import time


class DiskMonitor:
    """Collects real-time disk usage and I/O metrics for AgenticOS."""

    def __init__(self, sample_interval: float = 1.0):
        """
        Args:
            sample_interval: seconds to sample I/O speed over.
        """
        self.sample_interval = sample_interval

    @staticmethod
    def _bytes_to_gb(value_bytes: int) -> float:
        return round(value_bytes / (1024 ** 3), 2)

    @staticmethod
    def _bytes_to_mb(value_bytes: int) -> float:
        return round(value_bytes / (1024 ** 2), 2)

    def get_partitions_usage(self) -> list:
        """Usage stats for every mounted partition."""
        partitions = []
        for part in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(part.mountpoint)
            except PermissionError:
                # Some mountpoints (e.g. CD-ROM, network drives) may be inaccessible
                continue
            partitions.append({
                "device": part.device,
                "mountpoint": part.mountpoint,
                "fstype": part.fstype,
                "total_gb": self._bytes_to_gb(usage.total),
                "used_gb": self._bytes_to_gb(usage.used),
                "free_gb": self._bytes_to_gb(usage.free),
                "percent": usage.percent,
            })
        return partitions

    def get_io_counters(self) -> dict:
        """Cumulative disk I/O counters since boot."""
        io = psutil.disk_io_counters()
        if io is None:
            return {}
        return {
            "read_mb": self._bytes_to_mb(io.read_bytes),
            "write_mb": self._bytes_to_mb(io.write_bytes),
            "read_count": io.read_count,
            "write_count": io.write_count,
        }

    def get_io_speed_mbps(self) -> dict:
        """
        Read/write speed measured over `sample_interval` seconds.
        (Blocking call — takes `sample_interval` seconds to return.)
        """
        io_start = psutil.disk_io_counters()
        if io_start is None:
            return {"read_mbps": None, "write_mbps": None}

        time.sleep(self.sample_interval)
        io_end = psutil.disk_io_counters()

        read_speed = self._bytes_to_mb(io_end.read_bytes - io_start.read_bytes) / self.sample_interval
        write_speed = self._bytes_to_mb(io_end.write_bytes - io_start.write_bytes) / self.sample_interval

        return {
            "read_mbps": round(read_speed, 2),
            "write_mbps": round(write_speed, 2),
        }

    def get_snapshot(self, include_speed: bool = True) -> dict:
        """
        Single combined snapshot of all disk metrics.
        Set include_speed=False for a fast, non-blocking read.
        """
        snapshot = {
            "partitions": self.get_partitions_usage(),
            "io_counters": self.get_io_counters(),
            "timestamp": time.time(),
        }
        if include_speed:
            snapshot["io_speed"] = self.get_io_speed_mbps()
        return snapshot


if __name__ == "__main__":
    monitor = DiskMonitor(sample_interval=1.0)
    print("[Module 4] Disk Monitor — Day 2 Test")
    print(monitor.get_snapshot())