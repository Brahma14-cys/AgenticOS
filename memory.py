"""
Module 4 - Resource Monitor
File: memory.py

Responsibility:
    Monitor RAM (and swap) usage for AgenticOS.

Day 1 Scope (per Sprint Plan):
    - Basic memory monitoring skeleton
    - Total/used/available RAM, usage %, swap stats

Day 2 will NOT touch this file (Day 2 adds disk.py, network.py, gpu.py).
This file should already be functional by end of Day 1.
"""

import psutil
import time


class MemoryMonitor:
    """Collects real-time memory (RAM + swap) metrics for AgenticOS."""

    @staticmethod
    def _bytes_to_gb(value_bytes: int) -> float:
        return round(value_bytes / (1024 ** 3), 2)

    def get_ram_usage(self) -> dict:
        """Current RAM usage: total, used, available, percent."""
        vm = psutil.virtual_memory()
        return {
            "total_gb": self._bytes_to_gb(vm.total),
            "used_gb": self._bytes_to_gb(vm.used),
            "available_gb": self._bytes_to_gb(vm.available),
            "percent": vm.percent,
        }

    def get_swap_usage(self) -> dict:
        """Current swap usage: total, used, free, percent."""
        swap = psutil.swap_memory()
        return {
            "total_gb": self._bytes_to_gb(swap.total),
            "used_gb": self._bytes_to_gb(swap.used),
            "free_gb": self._bytes_to_gb(swap.free),
            "percent": swap.percent,
        }

    def is_under_pressure(self, threshold_percent: float = 85.0) -> bool:
        """
        Simple memory-pressure flag.
        Later (Day 3 integration) this feeds into the AI Scheduler /
        alerting so AgenticOS can react automatically, unlike stock
        Ubuntu which requires manual monitoring.
        """
        return psutil.virtual_memory().percent >= threshold_percent

    def get_snapshot(self) -> dict:
        """
        Single combined snapshot of all memory metrics.
        This is the primary method other modules (collector.py, exporter.py,
        AI Scheduler) will call.
        """
        return {
            "ram": self.get_ram_usage(),
            "swap": self.get_swap_usage(),
            "under_pressure": self.is_under_pressure(),
            "timestamp": time.time(),
        }


if __name__ == "__main__":
    # Manual test run for Day 1 — confirms monitoring has "started"
    monitor = MemoryMonitor()
    print("[Module 4] Memory Monitor — Day 1 Skeleton Test")
    print(monitor.get_snapshot())