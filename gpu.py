"""
Module 4 - Resource Monitor
File: gpu.py

Responsibility:
    Monitor GPU usage AND battery status for AgenticOS.
    (Grouped together in one file per Day 2 sprint scope: 3 files covering
    4 operations — Disk, Network, GPU, Battery.)

Day 2 Scope (per Sprint Plan):
    - GPU load, memory usage, temperature (if a supported GPU is present)
    - Battery percentage, charging status, time remaining

Note:
    GPU monitoring depends on the optional `GPUtil` package and only works
    with NVIDIA GPUs. On machines without a dedicated/NVIDIA GPU (very
    common on laptops, VMs, and CI machines), this degrades gracefully
    and reports gpu_available: False instead of crashing — this matters
    because Day 3 integration cannot afford this module to fail on
    teammates' machines that lack a GPU.
"""

import time

try:
    import GPUtil
    _GPU_LIB_AVAILABLE = True
except ImportError:
    _GPU_LIB_AVAILABLE = False

import psutil


class GPUMonitor:
    """Collects real-time GPU metrics for AgenticOS (NVIDIA only, optional)."""

    def is_available(self) -> bool:
        """True if GPUtil is installed AND at least one GPU is detected."""
        if not _GPU_LIB_AVAILABLE:
            return False
        try:
            return len(GPUtil.getGPUs()) > 0
        except Exception:
            return False

    def get_gpu_stats(self) -> list:
        """Load, memory, and temperature for each detected GPU."""
        if not self.is_available():
            return []

        gpus = GPUtil.getGPUs()
        return [
            {
                "id": gpu.id,
                "name": gpu.name,
                "load_percent": round(gpu.load * 100, 1),
                "memory_used_mb": round(gpu.memoryUsed, 1),
                "memory_total_mb": round(gpu.memoryTotal, 1),
                "memory_percent": round((gpu.memoryUsed / gpu.memoryTotal) * 100, 1)
                if gpu.memoryTotal else None,
                "temperature_c": gpu.temperature,
            }
            for gpu in gpus
        ]

    def get_snapshot(self) -> dict:
        """Single combined snapshot of GPU metrics."""
        return {
            "gpu_available": self.is_available(),
            "gpus": self.get_gpu_stats(),
            "timestamp": time.time(),
        }


class BatteryMonitor:
    """Collects real-time battery metrics for AgenticOS (laptops only)."""

    def is_available(self) -> bool:
        """True if the machine reports a battery (false for most desktops/servers)."""
        return psutil.sensors_battery() is not None

    def get_snapshot(self) -> dict:
        """Battery percentage, plugged-in status, and estimated time remaining."""
        battery = psutil.sensors_battery()
        if battery is None:
            return {
                "battery_available": False,
                "percent": None,
                "plugged_in": None,
                "time_left_minutes": None,
                "timestamp": time.time(),
            }

        # secsleft can be psutil.POWER_TIME_UNLIMITED (-1) or _UNKNOWN (-2)
        time_left = None
        if battery.secsleft not in (-1, -2):
            time_left = round(battery.secsleft / 60, 1)

        return {
            "battery_available": True,
            "percent": battery.percent,
            "plugged_in": battery.power_plugged,
            "time_left_minutes": time_left,
            "timestamp": time.time(),
        }


if __name__ == "__main__":
    gpu = GPUMonitor()
    battery = BatteryMonitor()
    print("[Module 4] GPU Monitor — Day 2 Test")
    print(gpu.get_snapshot())
    print("[Module 4] Battery Monitor — Day 2 Test")
    print(battery.get_snapshot())