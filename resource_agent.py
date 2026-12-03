"""
resource_agent.py — Day 3 Integration (Owner: Yeshwanth)

Connects THREE separate modules built on Day 1-2:

  1. Resource Monitor  (cpu.py, memory.py, disk.py, network.py, gpu.py)
     -> Yeshwanth, Days 1-2

  2. Agent Bus         (agent_bus.py, message.py, registry.py, queue.py)
     -> Moulya, Day 2

  3. Agentic Core       (agentic_core.py, startup.py, logger.py)
     -> Abhiram, Days 1-2

Day 3 goal (per sprint plan): "Connect Resource Monitor -> Live Telemetry"

What this file does:
  - Wraps the monitor classes into an "agent" that registers itself
    on Moulya's Agent Bus
  - Broadcasts telemetry on a repeating background thread (so it never
    blocks Abhiram's core run_forever() loop)
  - Uses Abhiram's central logging module (logger.py) — same central
    logging system as everything else, but routed to its OWN file
    (logs/resource.log) via component="resource", per the Module 8
    spec. Previously this reused core.logger directly, which silently
    dumped all resource telemetry into core.log instead of its own
    file — fixed as part of Module 8 wiring.

CONFIRMED (from cpu.py):
  cpu.py defines a CPUMonitor class with a get_snapshot() method
  (NOT a flat get_usage() function — that was a wrong guess in an
  earlier draft and caused an AttributeError when run).

ASSUMPTION STILL FLAGGED:
  memory.py / disk.py / network.py / gpu.py haven't been shared yet.
  cpu.py's own docstring says "collector.py, exporter.py, AI
  Scheduler will call get_snapshot()" — implying the other four
  modules follow the same pattern: a MemoryMonitor / DiskMonitor /
  NetworkMonitor / GPUMonitor class, each with get_snapshot().
  That's what's assumed below. If any of the four differ, only
  __init__() and collect_stats() need updating — the threading,
  bus wiring, and logging stay untouched.
"""

import threading
import time

from agent_bus import AgentBus
from logger import get_logger

from cpu import CPUMonitor
from memory import MemoryMonitor
from disk import DiskMonitor
from network import NetworkMonitor
from gpu import GPUMonitor


class ResourceAgent:
    AGENT_ID = "resource_agent"

    def __init__(self, core, bus: AgentBus, interval: int = 5):
        """
        core     - the AgenticCore instance (gives us .logger, .config, .state)
        bus      - a shared AgentBus instance (Moulya's module)
        interval - seconds between telemetry broadcasts
        """
        self.core = core
        self.bus = bus
        self.interval = interval

        # Module 8: own component logger -> logs/resource.log, not
        # core.log. Falls back to INFO if core.config isn't available
        # (e.g. when testing this file standalone with a fake core).
        try:
            log_level = core.config.get("core", "log_level", fallback="INFO")
        except Exception:
            log_level = "INFO"
        self.logger = get_logger(
            name="resource-agent", level=log_level, component="resource"
        )

        # Instantiate each monitor ONCE and reuse it — cheaper than
        # creating a new CPUMonitor() etc. on every single snapshot.
        self.cpu_monitor = CPUMonitor(sample_interval=1.0)
        self.memory_monitor = MemoryMonitor()
        self.disk_monitor = DiskMonitor()
        self.network_monitor = NetworkMonitor()
        self.gpu_monitor = GPUMonitor()

        self._thread = None
        self._running = False

        self.bus.register_agent(self.AGENT_ID)
        self.logger.info(f"[resource_agent] Registered on Agent Bus as '{self.AGENT_ID}'")

    # ------------------------------------------------------------
    # Data collection
    # ------------------------------------------------------------
    def collect_stats(self):
        """Pull current readings from each Day 1-2 monitor module."""
        return {
            "cpu": self.cpu_monitor.get_snapshot(),
            "memory": self.memory_monitor.get_snapshot(),
            "disk": self.disk_monitor.get_snapshot(),
            "network": self.network_monitor.get_snapshot(),
            "gpu": self.gpu_monitor.get_snapshot(),
        }

    # ------------------------------------------------------------
    # Publishing
    # ------------------------------------------------------------
    def publish_once(self):
        """Collect + broadcast a single telemetry snapshot. Used by the
        loop below, but also callable directly for a quick manual test."""
        stats = self.collect_stats()
        self.bus.broadcast(
            sender=self.AGENT_ID,
            msg_type="TELEMETRY_UPDATE",
            payload=stats,
        )
        self.logger.debug(f"[resource_agent] Telemetry broadcast: {stats}")
        return stats

    def _loop(self):
        while self._running:
            try:
                self.publish_once()
            except Exception as exc:
                # Don't let one bad reading kill the whole telemetry stream
                self.logger.error(f"[resource_agent] Publish failed: {exc}", exc_info=True)
            time.sleep(self.interval)

    def start(self):
        """Start broadcasting on a background thread. Non-blocking, so it's
        safe to call from AgenticCore.start() without freezing startup."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._loop, name="resource-agent", daemon=True
        )
        self._thread.start()
        self.logger.info(
            f"[resource_agent] Live telemetry started (every {self.interval}s)."
        )

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)
        self.logger.info("[resource_agent] Live telemetry stopped.")


# ------------------------------------------------------------------
# Standalone test — lets you verify this works WITHOUT running
# Abhiram's or Moulya's full modules end-to-end. Just proves your
# side is wired correctly against their interfaces.
# ------------------------------------------------------------------
if __name__ == "__main__":
    class _FakeCore:
        """Minimal stand-in for AgenticCore so you can test in isolation
        (no config.py / health.py needed for this test)."""
        pass

    bus = AgentBus()
    agent = ResourceAgent(_FakeCore(), bus, interval=3)
    agent.start()

    try:
        time.sleep(10)   # let it broadcast a few times
    finally:
        agent.stop()
        print("\n--- Verification ---")
        print("Registered agents:", bus.registry.list_agents())
        print("Total messages sent:", bus.queue_size())