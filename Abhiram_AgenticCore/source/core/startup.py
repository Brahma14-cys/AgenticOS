"""
startup.py — Startup sequence for AgenticOS Core

Defines the ordered steps the core runs when it boots.
Kept separate from agentic_core.py so the boot sequence
is easy to read, test, and extend module by module.

Day 2: steps are wrapped in error handling so if auto-startup fails
(e.g. at boot, unattended, with no one watching the terminal) the
exact failing step is captured in logs/core.error.log instead of a
bare traceback that only shows up if someone happens to check
`systemctl status` at the right moment.
"""

from logger import log_exception


class StartupError(Exception):
    """Raised when a startup step fails, so systemd can see the
    process exit non-zero and (per Restart=on-failure) retry."""


def run_startup_sequence(core):
    """
    Runs each startup step in order. `core` is the AgenticCore instance,
    so steps can update its state as they complete.
    """
    steps = [
        ("Loading configuration", _step_config_loaded),
        ("Starting logger", _step_logger_ready),
        ("Initializing enabled services", _step_start_services),
        ("Running startup health check", _step_health_check),
    ]

    for description, step_fn in steps:
        core.logger.info(f"[startup] {description} ...")
        try:
            step_fn(core)
        except Exception as exc:
            log_exception(core.logger, f"[startup] {description}", exc)
            core.state = "failed"
            raise StartupError(f"Startup step failed: {description}") from exc
        core.logger.info(f"[startup] {description} — OK")

    core.logger.info("[startup] AgenticOS Core startup sequence complete.")


def _step_config_loaded(core):
    # Config is already loaded by the time AgenticCore calls this,
    # this step just confirms it and logs what was found.
    core.logger.debug(f"Config loaded from: {core.config.path}")


def _step_logger_ready(core):
    core.logger.debug("Logger initialized and writing to logs/core.log")


def _step_start_services(core):
    for service_name in core.config.enabled_services():
        # Phase 1: services are stubs — real modules (Module 4, 5, ...)
        # will replace this with actual service objects.
        core.running_services.add(service_name)
        core.logger.info(f"Service registered: {service_name} (stub)")


def _step_health_check(core):
    core.state = "running"
