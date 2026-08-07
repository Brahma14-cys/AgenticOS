"""
config.py
Configuration management for the Security Agent.

AgenticOS v0.1 Alpha - Module 6 (Core Agents)
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AgentConfig:
    """Immutable configuration for the Security Agent."""

    agent_name: str = "security_agent"
    agent_version: str = "0.1.0"

    # Logging
    log_dir: Path = Path(os.environ.get("AGENTICOS_LOG_DIR", "logs"))
    log_file: str = "security_agent.log"
    log_level: int = logging.INFO
    log_to_console: bool = True

    # Persistence: every authorization decision (allow or deny) is appended
    # here, forming a tamper-evident audit trail independent of the
    # per-agent operational logs.
    data_dir: Path = Path(os.environ.get("AGENTICOS_DATA_DIR", "data"))
    audit_file: str = "security_audit.json"

    # Intents that require an audit entry and pass through policy checks
    # before being allowed to execute, even if the Intent Agent classified
    # them with high confidence.
    sensitive_intents: tuple = (
        "SYSTEM_SHUTDOWN",
        "SYSTEM_RESTART",
        "DELETE_FILE",
        "MOVE_FILE",
    )

    # Agent Bus integration (wired up for real once Module 5 lands)
    agent_bus_host: str = os.environ.get("AGENTICOS_BUS_HOST", "localhost")
    agent_bus_port: int = int(os.environ.get("AGENTICOS_BUS_PORT", "8765"))
    agent_id: str = "security"

    @property
    def log_path(self) -> Path:
        return self.log_dir / self.log_file

    @property
    def audit_path(self) -> Path:
        return self.data_dir / self.audit_file


def configure_logging(config: AgentConfig) -> logging.Logger:
    """Configure and return the module-level logger for the Security Agent."""
    config.log_dir.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(config.agent_name)
    logger.setLevel(config.log_level)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(config.log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    if config.log_to_console:
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    return logger


DEFAULT_CONFIG = AgentConfig()
