"""
Module 4 - Resource Monitor
File: collector.py

Responsibility:
    Aggregate CPU, Memory, Disk, Network, GPU, and Battery monitors into
    ONE unified snapshot — this is the "Complete Resource Monitor"
    deliverable for Day 2.

    Other modules (exporter.py on Day 2/3, the Agent Bus, the AI Scheduler)
    will call ResourceCollector.get_full_snapshot() rather than talking to
    each individual monitor file directly. This keeps Module 4's public
    interface small and stable as it grows.
"""

import time

from cpu import CPUMonitor
from memory import MemoryMonitor
from disk import DiskMonitor
from network import NetworkMonitor
from gpu import GPUMonitor, BatteryMonitor
from temperature import TemperatureMonitor


class ResourceCollector:
    """Unified entry point for all system resource metrics."""

    def __init__(self, sample_interval: float = 1.0):
        self.cpu = CPUMonitor(sample_interval=sample_interval)
        self.memory = MemoryMonitor()
        self.disk = DiskMonitor(sample_interval=sample_interval)
        self.network = NetworkMonitor(sample_interval=sample_interval)
        self.gpu = GPUMonitor()
        self.battery = BatteryMonitor()
        self.temperature = TemperatureMonitor()

    def get_full_snapshot(self, include_speed: bool = True) -> dict:
        """
        Full system snapshot combining every resource monitor.
        This is the "Complete Resource Monitor" output.

        Note: with include_speed=True, this call blocks for roughly
        3x sample_interval seconds total (cpu + disk + network each sample
        independently). Fine for Day 2 testing; Day 3 integration can
        parallelize this with threads/asyncio if needed.
        """
        return {
            "cpu": self.cpu.get_snapshot(),
            "memory": self.memory.get_snapshot(),
            "disk": self.disk.get_snapshot(include_speed=include_speed),
            "network": self.network.get_snapshot(include_speed=include_speed),
            "gpu": self.gpu.get_snapshot(),
            "battery": self.battery.get_snapshot(),
            "temperature": self.temperature.get_snapshot(),
            "collected_at": time.time(),
        }


if __name__ == "__main__":
    collector = ResourceCollector(sample_interval=1.0)
    print("[Module 4] Complete Resource Monitor — Day 2 Full Snapshot")
    import json
    print(json.dumps(collector.get_full_snapshot(), indent=2))