"""
Configuration Loader.

Responsible for safely loading YAML configuration files.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .exceptions import (
    ConfigFileNotFoundError,
    ConfigLoadError,
)

from .logger import get_logger

logger = get_logger(__name__)


class ConfigLoader:
    """
    Loads YAML configuration files.

    This class only reads configuration.
    Validation and defaults are handled elsewhere.
    """

    SUPPORTED_EXTENSIONS = {".yaml", ".yml"}

    @staticmethod
    def load(file_path: str | Path) -> dict[str, Any]:
        """
        Load a YAML configuration file.

        Parameters
        ----------
        file_path
            Path to YAML configuration file.

        Returns
        -------
        dict
            Parsed configuration.

        Raises
        ------
        ConfigFileNotFoundError
            If the file does not exist.

        ConfigLoadError
            If parsing fails.
        """

        path = Path(file_path)

        logger.info("Loading configuration: %s", path)

        if not path.exists():
            logger.error("Configuration file not found: %s", path)
            raise ConfigFileNotFoundError(path)

        if path.suffix not in ConfigLoader.SUPPORTED_EXTENSIONS:
            logger.error("Unsupported configuration format: %s", path)
            raise ConfigLoadError(
                f"Unsupported file type: {path.suffix}"
            )

        try:

            with path.open(
                "r",
                encoding="utf-8",
            ) as stream:

                data = yaml.safe_load(stream)

            if data is None:
                data = {}

            logger.info("Loaded %s successfully", path)

            return data

        except yaml.YAMLError as exc:

            logger.exception("YAML parsing failed.")

            raise ConfigLoadError(
                f"Invalid YAML in {path}"
            ) from exc

        except Exception as exc:

            logger.exception("Unexpected loading error.")

            raise ConfigLoadError(
                f"Failed loading {path}"
            ) from exc
