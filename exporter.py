"""
Module 4 - Resource Monitor
File: exporter.py

Responsibility:
    Take the unified snapshot from collector.py (ResourceCollector) and
    EXPOSE it outward as JSON — either as a file on disk, or as a JSON
    string/dict in memory — so other modules can consume it without
    needing to import and drive ResourceCollector themselves.

    Downstream consumers (Day 3+):
        - Module 5 (Agent Bus)   -> reads exported JSON, broadcasts it
        - Module 7 (AI Scheduler)-> reads exported JSON for load prediction
        - Module 8 (Logging)     -> can log each export as a history record
"""

import json
import time
from pathlib import Path

from collector import ResourceCollector


class ResourceExporter:
    """Exports ResourceCollector snapshots as JSON (file and/or string)."""

    def __init__(self, sample_interval: float = 1.0,
                 export_path: str = "resource_snapshot.json"):
        self.collector = ResourceCollector(sample_interval=sample_interval)
        self.export_path = Path(export_path)

    def to_json_string(self, include_speed: bool = True) -> str:
        """Return the latest full snapshot as a pretty-printed JSON string."""
        snapshot = self.collector.get_full_snapshot(include_speed=include_speed)
        return json.dumps(snapshot, indent=2)

    def export_to_file(self, include_speed: bool = True) -> Path:
        """
        Write the latest full snapshot to `self.export_path` as JSON.
        Other modules can simply read this file rather than importing
        ResourceCollector directly — keeps Module 4 loosely coupled from
        whoever consumes its data.
        """
        json_str = self.to_json_string(include_speed=include_speed)
        self.export_path.write_text(json_str, encoding="utf-8")
        return self.export_path

    def run_periodic(self, interval_seconds: int = 5, iterations: int = 3,
                      include_speed: bool = False):
        """
        Repeatedly export snapshots on a timer.
        include_speed defaults to False here since disk/network speed
        sampling is itself blocking — keep periodic exports fast unless
        you specifically need throughput numbers.

        `iterations` caps the loop for safe testing; Day 3 integration
        can wire this into a real background service / daemon instead.
        """
        for i in range(iterations):
            path = self.export_to_file(include_speed=include_speed)
            print(f"[Exporter] Snapshot {i + 1}/{iterations} written to {path}")
            if i < iterations - 1:
                time.sleep(interval_seconds)


if __name__ == "__main__":
    exporter = ResourceExporter(sample_interval=1.0,
                                 export_path="resource_snapshot.json")
    print("[Module 4] Exporter — Day 2 Test (single export)")
    path = exporter.export_to_file()
    print(f"Exported Complete Resource Monitor snapshot -> {path.resolve()}")