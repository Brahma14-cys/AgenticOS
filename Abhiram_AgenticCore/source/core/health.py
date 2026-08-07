"""
health.py — Health monitoring for AgenticOS Core

Provides:
- Core health status
- CPU, Memory and Disk usage
- Health JSON output (logs/health.json)
"""

import json
import os
import time
import psutil

HEALTH_FILE = os.path.join("logs", "health.json")


class HealthCheck:
    def __init__(self, core):
        self.core = core

    def status(self) -> dict:
        """Return current health information."""

        return {
            "service": self.core.config.get("core", "service_name"),
            "version": self.core.config.get("core", "version"),

            "state": self.core.state,
            "status": "healthy" if self.is_healthy() else "unhealthy",

            "cpu_percent": psutil.cpu_percent(interval=0.2),
            "memory_percent": psutil.virtual_memory().percent,
            "disk_percent": psutil.disk_usage("/").percent,

            "uptime_seconds": round(
                time.time() - self.core.start_time,
                2,
            ),

            "services_running": sorted(
                list(self.core.running_services)
            ),

            "process_id": os.getpid(),

            "last_checked": time.strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
        }

    def is_healthy(self) -> bool:
        """Return True if the core is healthy."""

        if self.core.state != "running":
            return False

        if psutil.cpu_percent(interval=0.1) > 95:
            return False

        if psutil.virtual_memory().percent > 95:
            return False

        if psutil.disk_usage("/").percent > 95:
            return False

        return True

    def write_status_file(self):
        """Write current health to logs/health.json."""

        os.makedirs(
            os.path.dirname(HEALTH_FILE),
            exist_ok=True,
        )

        temp_file = HEALTH_FILE + ".tmp"

        with open(temp_file, "w") as f:
            json.dump(
                self.status(),
                f,
                indent=4,
            )

        os.replace(temp_file, HEALTH_FILE)


if __name__ == "__main__":
    print({
        "status": "healthy"
    })
