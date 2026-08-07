"""
agentic_core.py — AgenticOS Core

Responsible for:
  - Loading configuration
  - Starting services
  - Managing lifecycle (start / stop / restart)
  - Logging
  - Periodic health monitoring

Day 2 Features:
  - Automatic startup support through systemd
  - Continuous health monitoring
  - Health status written to logs/health.json
  - Graceful shutdown
"""

import os
import signal
import time

from config import Config
from logger import get_logger
from health import HealthCheck
from startup import run_startup_sequence
from bus.agent_bus import AgentBus


class AgenticCore:
    def __init__(self, config_path: str = None):
        # Load configuration
        self.config = Config(config_path) if config_path else Config()

        # Initialize logger
        self.logger = get_logger(
            name=self.config.get("core", "service_name"),
            level=self.config.get("core", "log_level"),
        )

        # Core state
        self.state = "stopped"      # stopped -> starting -> running -> stopping
        self.start_time = time.time()
        self.running_services = set()

        # Health monitor
        self.health = HealthCheck(self)

        # ==========================================================
        # Agent Bus
        # ==========================================================
        self.bus = AgentBus()

        # Main loop control
        self._should_run = True

        # Register shutdown signals
        signal.signal(signal.SIGTERM, self._handle_shutdown_signal)
        signal.signal(signal.SIGINT, self._handle_shutdown_signal)

    # ==========================================================
    # Lifecycle
    # ==========================================================

    def start(self):
        """Start the Agentic Core."""

        self.state = "starting"

        self.logger.info("===================================")
        self.logger.info("Starting AgenticOS Core...")
        self.logger.info("===================================")

        # Run startup sequence
        run_startup_sequence(self)

        # ==========================================================
        # Agent Bus Integration
        # ==========================================================

        self.logger.info("Initializing Agent Bus...")

        # Register Core
        self.bus.register_agent("core")

        self.logger.info("Core registered with Agent Bus.")

        # Send startup event
        self.bus.send_message(
            sender="core",
            receiver="core",
            msg_type="CORE_STARTED",
            payload={
                "status": "running",
                "pid": self._pid(),
            },
        )

        # Receive startup event
        message = self.bus.receive_message("core")

        if message:
            self.logger.info(f"Bus Message Received: {message}")

        # ==========================================================

        self.state = "running"

        self.logger.info(
            f"AgenticOS Core started successfully (PID={self._pid()})"
        )

        # Create first health snapshot
        self.health.write_status_file()

    def stop(self):
        """Gracefully stop all running services."""

        self.state = "stopping"

        self.logger.info("Stopping AgenticOS Core...")

        for service in list(self.running_services):
            self.logger.info(f"Stopping service: {service}")
            self.running_services.discard(service)

        self.state = "stopped"

        # Final health snapshot
        self.health.write_status_file()

        self.logger.info("AgenticOS Core stopped successfully.")

    def restart(self):
        """Restart the Agentic Core."""

        self.logger.info("Restart requested.")

        self.stop()

        self.start_time = time.time()

        self.start()

    # ==========================================================
    # Main Loop
    # ==========================================================

    def run_forever(self):
        """
        Keeps the Agentic Core alive.

        Periodically performs health checks
        and updates health.json.
        """

        self.start()

        interval = self.config.getint(
            "core",
            "health_check_interval",
            fallback=5,
        )

        try:

            while self._should_run:

                status = self.health.status()

                if self.health.is_healthy():
                    self.logger.debug(f"Health OK: {status}")
                else:
                    self.logger.warning(f"Health Check Failed: {status}")

                # Update health file
                self.health.write_status_file()

                time.sleep(interval)

        except Exception as exc:

            self.logger.exception(f"Unexpected runtime error: {exc}")

        finally:

            self.stop()

    # ==========================================================
    # Shutdown Handling
    # ==========================================================

    def _handle_shutdown_signal(self, signum, frame):
        """Handle SIGINT and SIGTERM."""

        self.logger.info(
            f"Received signal {signum}. Initiating graceful shutdown..."
        )

        self._should_run = False

    # ==========================================================
    # Utilities
    # ==========================================================

    @staticmethod
    def _pid():
        """Return current process ID."""
        return os.getpid()
