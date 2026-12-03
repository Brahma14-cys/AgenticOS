"""
Module 4 - Resource Monitor
File: cpu.py

Responsibility:
    Monitor CPU usage for AgenticOS.

Day 1 Scope (per Sprint Plan):
    - Basic CPU monitoring skeleton
    - Overall usage %, per-core usage, frequency, core count

Day 2 will NOT touch this file (Day 2 adds disk.py, network.py, gpu.py).
This file should already be functional by end of Day 1.
"""

import psutil
import time


class CPUMonitor:
    """Collects real-time CPU metrics for AgenticOS."""

    def __init__(self, sample_interval: float = 1.0):
        """
        Args:
            sample_interval: seconds to sample CPU usage over (blocking).
        """
        self.sample_interval = sample_interval

    def get_usage_percent(self) -> float:
        """Overall CPU usage as a percentage (0-100)."""
        return psutil.cpu_percent(interval=self.sample_interval)

    def get_per_core_usage(self) -> list:
        """CPU usage percentage for each core individually."""
        return psutil.cpu_percent(interval=self.sample_interval, percpu=True)

    def get_core_count(self) -> dict:
        """Physical vs logical core count."""
        return {
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
        }

    def get_frequency_mhz(self) -> dict:
        """Current, min, and max CPU frequency in MHz."""
        freq = psutil.cpu_freq()
        if freq is None:
            return {"current": None, "min": None, "max": None}
        return {
            "current": round(freq.current, 2),
            "min": round(freq.min, 2),
            "max": round(freq.max, 2),
        }

    def get_load_average(self) -> tuple:
        """1, 5, 15 minute load averages (Linux only)."""
        try:
            return psutil.getloadavg()
        except (AttributeError, OSError):
            return (None, None, None)

    def get_snapshot(self) -> dict:
        """
        Single combined snapshot of all CPU metrics.
        This is the primary method other modules (collector.py, exporter.py,
        AI Scheduler) will call.
        """
        return {
            "usage_percent": self.get_usage_percent(),
            "cores": self.get_core_count(),
            "frequency_mhz": self.get_frequency_mhz(),
            "load_average": self.get_load_average(),
            "timestamp": time.time(),
        }


if __name__ == "__main__":
    # Manual test run for Day 1 — confirms monitoring has "started"
    monitor = CPUMonitor(sample_interval=1.0)
    print("[Module 4] CPU Monitor — Day 1 Skeleton Test")
    print(monitor.get_snapshot())