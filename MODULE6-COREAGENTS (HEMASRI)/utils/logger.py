"""
logger.py
Thread-safe logging configuration for AgenticOS Day 4 Testing.
Provides specific loggers for workflow, permission, and parallel tests.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path


def setup_logger(name: str, log_file: str) -> logging.Logger:
    """Sets up a logger that writes to a specific file in the logs directory."""
    log_dir = Path("agenticos/logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # Avoid duplicate handlers if logger already configured
    if not logger.handlers:
        file_handler = logging.FileHandler(log_dir / log_file, encoding="utf-8")
        formatter = logging.Formatter(
            "[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
        
        # Also print warning/error messages to stdout
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
    return logger


# Initialize thread-safe loggers
workflow_logger = setup_logger("WorkflowLogger", "workflow.log")
permission_logger = setup_logger("PermissionLogger", "permission.log")
parallel_logger = setup_logger("ParallelLogger", "parallel.log")
