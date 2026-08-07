"""
config.py
Configuration management for the File Agent.

AgenticOS v0.1 Alpha - Module 6 (Core Agents)
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AgentConfig:
    """Immutable configuration for the File Agent."""

    agent_name: str = "file_agent"
    agent_version: str = "0.1.0"

    # Logging
    log_dir: Path = Path(os.environ.get("AGENTICOS_LOG_DIR", "logs"))
    log_file: str = "file_agent.log"
    log_level: int = logging.INFO
    log_to_console: bool = True

    # All file operations are sandboxed under this directory so the agent
    # can never read, write, or delete anything outside AgenticOS-managed
    # storage - regardless of what a caller passes in as a path.
    workspace_dir: Path = Path(os.environ.get("AGENTICOS_WORKSPACE_DIR", "workspace")).resolve()

    # Agent Bus integration (wired up for real once Module 5 lands)
    agent_bus_host: str = os.environ.get("AGENTICOS_BUS_HOST", "localhost")
    agent_bus_port: int = int(os.environ.get("AGENTICOS_BUS_PORT", "8765"))
    agent_id: str = "file"

    @property
    def log_path(self) -> Path:
        return self.log_dir / self.log_file


def configure_logging(config: AgentConfig) -> logging.Logger:
    """Configure and return the module-level logger for the File Agent."""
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
