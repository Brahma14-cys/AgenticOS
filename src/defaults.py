"""
Default Configuration Manager.

Restores configuration files from the defaults directory.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from .exceptions import ConfigFileNotFoundError
from .logger import get_logger

logger = get_logger(__name__)


class DefaultManager:

    DEFAULT_DIRECTORY = Path("defaults")

    CONFIG_DIRECTORY = Path("config")

    @classmethod
    def reset(
        cls,
        config_name: str,
    ) -> None:

        source = cls.DEFAULT_DIRECTORY / f"{config_name}.yaml"

        target = cls.CONFIG_DIRECTORY / f"{config_name}.yaml"

        if not source.exists():

            raise ConfigFileNotFoundError(source)

        shutil.copy2(
            source,
            target,
        )

        logger.info(
            "Reset configuration '%s'",
            config_name,
        )
