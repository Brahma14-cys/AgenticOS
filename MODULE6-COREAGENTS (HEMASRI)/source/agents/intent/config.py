"""
config.py
Configuration management for the Intent Agent.

AgenticOS v0.1 Alpha - Module 6 (Core Agents)
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AgentConfig:
    """Immutable configuration for the Intent Agent."""

    agent_name: str = "intent_agent"
    agent_version: str = "0.1.0"

    # Logging
    log_dir: Path = Path(os.environ.get("AGENTICOS_LOG_DIR", "logs"))
    log_file: str = "intent_agent.log"
    log_level: int = logging.INFO
    log_to_console: bool = True

    # Matching behaviour
    # Minimum similarity score (0.0 - 1.0) required before a command is
    # accepted as a known intent instead of falling back to UNKNOWN.
    fuzzy_match_threshold: float = 0.72

    # Agent Bus integration (wired up for real on Day 2, Module 5)
    agent_bus_host: str = os.environ.get("AGENTICOS_BUS_HOST", "localhost")
    agent_bus_port: int = int(os.environ.get("AGENTICOS_BUS_PORT", "8765"))
    agent_id: str = "intent"

    @property
    def log_path(self) -> Path:
        """Full path to the log file for this agent."""
        return self.log_dir / self.log_file


def configure_logging(config: AgentConfig) -> logging.Logger:
    """
    Configure and return the module-level logger for the Intent Agent.

    Idempotent: calling this multiple times with the same config will not
    attach duplicate handlers to the logger.
    """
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


# Shared default configuration instance used across the agent unless a
# caller (e.g. tests, or the Agent Bus supervisor) injects its own.
DEFAULT_CONFIG = AgentConfig()
