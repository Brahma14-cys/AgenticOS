"""
logger.py — Central Logging for AgenticOS (Module 8)

Owner: Yeshwanth

One shared logging system used by every module (Agentic Core, Resource
Monitor, Agent Bus, Scheduler, and security-related events). Each
subsystem writes to its own rotating file under logs/, per the Module 8
spec:

    logs/core.log
    logs/resource.log
    logs/scheduler.log
    logs/agent_bus.log
    logs/security.log

Responsibilities covered
-------------------------
• Central logging  -> single get_logger() entry point for all modules
• Rotation          -> RotatingFileHandler, 5MB per file, 3 backups
• Error logging     -> standard ERROR/CRITICAL levels land in the
                        component's own file; log_exception() helper
                        attaches a full traceback
• Debug logging     -> pass level="DEBUG" to capture verbose output in
                        the file without flooding the console

Backwards compatible with the Day 1/2 version of this file: calling
get_logger(name, level) with no `component` still works and defaults
to core.log, so agentic_core.py needs no changes.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = "logs"

# Module 8 spec: exactly these five log files, one per subsystem
COMPONENT_LOG_FILES = {
    "core": "core.log",
    "resource": "resource.log",
    "scheduler": "scheduler.log",
    "agent_bus": "agent_bus.log",
    "security": "security.log",
}

DEFAULT_COMPONENT = "core"

_MAX_BYTES = 5 * 1024 * 1024   # 5 MB per file before rotating
_BACKUP_COUNT = 3              # keep 3 rotated backups (.1, .2, .3)

# Track which loggers we've already wired up, keyed by (name, component,
# level) — lets get_logger() be called repeatedly/from multiple modules
# without stacking duplicate handlers, while still allowing the *same*
# name to be reused legitimately for a different component if ever needed.
_CONFIGURED_LOGGERS = set()


def _infer_component(name: str) -> str:
    """
    Best-effort guess of which log file a logger belongs to, based on
    its name. Only used when `component` isn't explicitly passed in.
    Explicit `component=` is always preferred — teammates wiring in
    agent_bus.py / scheduler.py / security code should pass it directly
    rather than relying on name-sniffing.
    """
    lname = name.lower()
    if "resource" in lname:
        return "resource"
    if "scheduler" in lname:
        return "scheduler"
    if "bus" in lname:
        return "agent_bus"
    if "security" in lname:
        return "security"
    return DEFAULT_COMPONENT


def get_logger(name: str = "agentic-core",
               level: str = "INFO",
               component: str = None) -> logging.Logger:
    """
    Get (or create) a logger that writes to the correct subsystem log
    file under logs/.

    Args:
        name: logger name, usually the service/module name
              (e.g. "agentic-core", "resource-agent", "scheduler",
              "agent-bus", "security")
        level: minimum log level for this logger — "DEBUG", "INFO",
              "WARNING", "ERROR", or "CRITICAL"
        component: explicitly choose the log file — one of
              "core", "resource", "scheduler", "agent_bus", "security".
              If omitted, it's inferred from `name`.

    Example:
        # Core (Abhiram) — unchanged, defaults to core.log
        logger = get_logger(name="agentic-core", level="INFO")

        # Resource Monitor (Yeshwanth) — explicit component
        logger = get_logger(name="resource-agent", level="DEBUG",
                             component="resource")

        # Agent Bus (Moulya)
        logger = get_logger(name="agent-bus", level="INFO",
                             component="agent_bus")

        # Scheduler (Jeremy)
        logger = get_logger(name="scheduler", level="INFO",
                             component="scheduler")

        # Security events (any module)
        logger = get_security_logger()
    """

    os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger(name)

    config_key = (name, component)
    if config_key in _CONFIGURED_LOGGERS and logger.handlers:
        return logger

    resolved_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(resolved_level)

    resolved_component = component or _infer_component(name)
    log_filename = COMPONENT_LOG_FILES.get(
        resolved_component, COMPONENT_LOG_FILES[DEFAULT_COMPONENT]
    )
    log_path = os.path.join(LOG_DIR, log_filename)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ------------------------------
    # Rotating file handler — this component's own log file, captures
    # everything down to this logger's configured level (DEBUG included
    # if requested)
    # ------------------------------
    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=_MAX_BYTES,
        backupCount=_BACKUP_COUNT,
    )
    file_handler.setLevel(resolved_level)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # ------------------------------
    # Console mirror — always INFO+ regardless of file level, so
    # DEBUG-level file logging doesn't flood the terminal during demos
    # ------------------------------
    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    logger.propagate = False

    _CONFIGURED_LOGGERS.add(config_key)

    return logger


def get_security_logger(name: str = "security", level: str = "INFO") -> logging.Logger:
    """Convenience wrapper for security-related events (auth, access, policy)."""
    return get_logger(name=name, level=level, component="security")


def log_exception(logger: logging.Logger, context: str, exc: Exception):
    """
    Log an exception with a full traceback, in a consistent format
    across every module.

    Example:
        try:
            ...
        except Exception as exc:
            log_exception(logger, "Startup", exc)
    """
    logger.error(
        f"[{context}] {exc.__class__.__name__}: {exc}",
        exc_info=True,
    )