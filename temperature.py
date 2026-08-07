"""
Module 4 - Resource Monitor
File: temperature.py

Responsibility:
    Monitor system temperature (CPU, and other available sensors) for
    AgenticOS.

Day 2 Scope (added):
    - Per-sensor temperature readings (current, high, critical thresholds)
    - A simple overheating flag other modules (AI Scheduler, alerts) can use

Note:
    Hardware temperature sensors are exposed differently across platforms.
    `psutil.sensors_temperatures()` only works on Linux (which is what
    AgenticOS itself runs on), and even there only if the machine exposes
    sensors via the kernel (`lm-sensors` / `/sys/class/hwmon`). On Windows/
    macOS dev machines this will report temp_available: False — that's
    expected during Day 2 dev/testing and will report real data once this
    runs on the actual AgenticOS Linux build.
"""

import time

import psutil


class TemperatureMonitor:
    """Collects real-time temperature sensor data for AgenticOS."""

    def is_available(self) -> bool:
        """True if the platform exposes any temperature sensors."""
        sensors_fn = getattr(psutil, "sensors_temperatures", None)
        if sensors_fn is None:
            return False
        try:
            return len(sensors_fn()) > 0
        except Exception:
            return False

    def get_sensor_readings(self) -> dict:
        """All temperature sensors, grouped by sensor/chip name."""
        if not self.is_available():
            return {}

        readings = {}
        for chip_name, entries in psutil.sensors_temperatures().items():
            readings[chip_name] = [
                {
                    "label": entry.label or chip_name,
                    "current_c": entry.current,
                    "high_c": entry.high,
                    "critical_c": entry.critical,
                }
                for entry in entries
            ]
        return readings

    def is_overheating(self, fallback_threshold_c: float = 85.0) -> bool:
        """
        True if any sensor's current reading has hit its own critical
        threshold, or the fallback threshold if the sensor doesn't define one.
        This feeds into automatic alerting (AgenticOS advantage over
        stock Ubuntu's manual monitoring).
        """
        if not self.is_available():
            return False

        for entries in psutil.sensors_temperatures().values():
            for entry in entries:
                limit = entry.critical or fallback_threshold_c
                if entry.current is not None and entry.current >= limit:
                    return True
        return False

    def get_snapshot(self) -> dict:
        """Single combined snapshot of all temperature metrics."""
        return {
            "temp_available": self.is_available(),
            "sensors": self.get_sensor_readings(),
            "overheating": self.is_overheating(),
            "timestamp": time.time(),
        }


if __name__ == "__main__":
    monitor = TemperatureMonitor()
    print("[Module 4] Temperature Monitor — Day 2 Test")
    print(monitor.get_snapshot())