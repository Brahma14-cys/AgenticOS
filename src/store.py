"""
Thread-safe configuration store.

Stores validated configuration in memory.
"""

from __future__ import annotations

from threading import RLock
from typing import Any


class ConfigStore:
    """
    Thread-safe in-memory configuration store.
    """

    def __init__(self) -> None:

        self._configs: dict[str, dict[str, Any]] = {}

        self._lock = RLock()

    def set(
        self,
        config_name: str,
        data: dict[str, Any],
    ) -> None:

        with self._lock:

            self._configs[config_name] = data

    def get(
        self,
        config_name: str,
    ) -> dict[str, Any]:

        with self._lock:

            return self._configs[config_name]

    def exists(
        self,
        config_name: str,
    ) -> bool:

        with self._lock:

            return config_name in self._configs

    def list(
        self,
    ) -> list[str]:

        with self._lock:

            return sorted(self._configs.keys())

    def clear(
        self,
    ) -> None:

        with self._lock:

            self._configs.clear()

    def snapshot(
        self,
    ) -> dict[str, dict[str, Any]]:

        with self._lock:

            return self._configs.copy()
