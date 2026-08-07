"""
logger.py — Central logging for AgenticOS Core

Features
--------
• Rotating core log
• Separate error log
• Console output
• Helper function for exception logging
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = "logs"

CORE_LOG = os.path.join(LOG_DIR, "core.log")
ERROR_LOG = os.path.join(LOG_DIR, "core.error.log")


def get_logger(name: str = "agentic-core",
               level: str = "INFO") -> logging.Logger:

    os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(
        getattr(logging, level.upper(), logging.INFO)
    )

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # ------------------------------
    # Main Log
    # ------------------------------

    file_handler = RotatingFileHandler(
        CORE_LOG,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
    )

    file_handler.setLevel(logging.INFO)

    file_handler.setFormatter(formatter)

    # ------------------------------
    # Error Log
    # ------------------------------

    error_handler = RotatingFileHandler(
        ERROR_LOG,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
    )

    error_handler.setLevel(logging.WARNING)

    error_handler.setFormatter(formatter)

    # ------------------------------
    # Console
    # ------------------------------

    stream_handler = logging.StreamHandler()

    stream_handler.setLevel(logging.INFO)

    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(error_handler)
    logger.addHandler(stream_handler)

    logger.propagate = False

    return logger


def log_exception(logger, context: str, exc: Exception):
    """
    Log an exception with traceback.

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
