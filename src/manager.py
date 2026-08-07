"""
Configuration Manager.

Provides the public API for the AgenticOS configuration system.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .defaults import DefaultManager
from .exceptions import ConfigKeyError
from .loader import ConfigLoader
from .logger import get_logger
from .saver import ConfigSaver
from .store import ConfigStore
from .validator import ConfigValidator

logger = get_logger(__name__)


class ConfigManager:
    """
    Central configuration manager.

    Responsibilities
    ----------------
    - Load configuration files
    - Validate configuration
    - Store configuration in memory
    - Read configuration values
    - Update configuration values
    - Save configuration files
    - Reload configuration files
    - Reset configuration to defaults
    """

    CONFIG_DIRECTORY = Path("config")

    def __init__(self) -> None:
        self._store = ConfigStore()
        self.load_all()

    # ==========================================================
    # Loading
    # ==========================================================

    def load_all(self) -> None:
        """
        Load and validate every configuration file.
        """

        logger.info("Loading all configuration files.")

        self._store.clear()

        for file in sorted(self.CONFIG_DIRECTORY.glob("*.yaml")):

            config_name = file.stem

            config = ConfigLoader.load(file)

            ConfigValidator.validate(
                config_name,
                config,
            )

            self._store.set(
                config_name,
                config,
            )

        logger.info(
            "%d configuration files loaded.",
            len(self._store.list()),
        )

    def reload(
        self,
        config_name: str,
    ) -> None:
        """
        Reload a configuration from disk.
        """

        path = self.CONFIG_DIRECTORY / f"{config_name}.yaml"

        config = ConfigLoader.load(path)

        ConfigValidator.validate(
            config_name,
            config,
        )

        self._store.set(
            config_name,
            config,
        )

        logger.info(
            "Reloaded configuration '%s'",
            config_name,
        )

    # ==========================================================
    # Read API
    # ==========================================================

    def list_configs(self) -> list[str]:
        """
        Return every loaded configuration name.
        """

        return self._store.list()

    def exists(
        self,
        config_name: str,
    ) -> bool:
        """
        Check whether a configuration exists.
        """

        return self._store.exists(config_name)

    def get(
        self,
        config_name: str,
    ) -> dict[str, Any]:
        """
        Return an entire configuration.
        """

        if not self.exists(config_name):
            raise ConfigKeyError(
                f"Unknown configuration: {config_name}"
            )

        return self._store.get(config_name)

    def get_value(
        self,
        config_name: str,
        key: str,
    ) -> Any:
        """
        Return a single configuration value.
        """

        config = self.get(config_name)

        try:
            return config[config_name][key]

        except KeyError as exc:
            raise ConfigKeyError(
                f"Key '{key}' not found in '{config_name}'"
            ) from exc

    def snapshot(self) -> dict[str, dict[str, Any]]:
        """
        Return a copy of every loaded configuration.
        """

        return self._store.snapshot()

    # ==========================================================
    # Write API
    # ==========================================================

    def set_value(
        self,
        config_name: str,
        key: str,
        value: Any,
    ) -> None:
        """
        Update a configuration value.

        Validation is performed before storing.
        """

        config = self.get(config_name)

        config[config_name][key] = value

        ConfigValidator.validate(
            config_name,
            config,
        )

        self._store.set(
            config_name,
            config,
        )

        logger.info(
            "Updated %s.%s",
            config_name,
            key,
        )

    def save(
        self,
        config_name: str,
    ) -> None:
        """
        Persist a configuration to disk.
        """

        config = self.get(config_name)

        ConfigSaver.save(
            self.CONFIG_DIRECTORY / f"{config_name}.yaml",
            config,
        )

        logger.info(
            "Saved configuration '%s'",
            config_name,
        )

    # ==========================================================
    # Defaults
    # ==========================================================

    def reset(
        self,
        config_name: str,
    ) -> None:
        """
        Restore a configuration from the defaults directory.
        """

        if not self.exists(config_name):
            raise ConfigKeyError(
                f"Unknown configuration: {config_name}"
            )

        DefaultManager.reset(config_name)

        self.reload(config_name)

        logger.info(
            "Restored configuration '%s' from defaults.",
            config_name,
        )
