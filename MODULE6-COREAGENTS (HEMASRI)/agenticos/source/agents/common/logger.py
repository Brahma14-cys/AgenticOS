"""
AgenticOS
Central Logging Utility

Author : Hema Shri
Day 3

Provides a single logger instance for all agents.
"""

from __future__ import annotations

import logging
import logging.handlers
import os
from pathlib import Path


# ---------------------------------------------------------
# Log Directory
# ---------------------------------------------------------

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

LOG_FILE = LOG_DIR / "agenticos.log"


# ---------------------------------------------------------
# Formatter
# ---------------------------------------------------------

LOG_FORMAT = (
    "[%(asctime)s] "
    "[%(levelname)s] "
    "[%(name)s] "
    "%(message)s"
)

DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

formatter = logging.Formatter(
    LOG_FORMAT,
    DATE_FORMAT
)


# ---------------------------------------------------------
# Logger Factory
# ---------------------------------------------------------

_created_loggers = {}


def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured logger.

    Every agent should call this function.

    Example

    logger = get_logger("IntentAgent")
    """

    if name in _created_loggers:
        return _created_loggers[name]

    logger = logging.getLogger(name)

    logger.setLevel(logging.INFO)

    logger.propagate = False

    if logger.handlers:
        return logger

    # -----------------------------
    # Console
    # -----------------------------

    console = logging.StreamHandler()

    console.setFormatter(formatter)

    logger.addHandler(console)

    # -----------------------------
    # Rotating File
    # -----------------------------

    file_handler = logging.handlers.RotatingFileHandler(

        filename=LOG_FILE,

        maxBytes=5 * 1024 * 1024,

        backupCount=5,

        encoding="utf-8"

    )

    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)

    _created_loggers[name] = logger

    return logger


# ---------------------------------------------------------
# Utility
# ---------------------------------------------------------

def set_level(level: str):
    """
    Change log level globally.

    Example

    set_level("DEBUG")
    """

    level = level.upper()

    numeric = getattr(logging, level, logging.INFO)

    for logger in _created_loggers.values():
        logger.setLevel(numeric)


def shutdown():
    """
    Flush all loggers.
    """

    logging.shutdown()