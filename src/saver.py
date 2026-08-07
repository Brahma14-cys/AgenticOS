"""
Configuration Saver.

Safely writes configuration files using atomic replacement.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .exceptions import ConfigSaveError
from .logger import get_logger

logger = get_logger(__name__)


class ConfigSaver:
    """
    Save configuration safely.
    """

    @staticmethod
    def save(
        file_path: str | Path,
        data: dict[str, Any],
    ) -> None:

        path = Path(file_path)

        tmp_path = path.with_suffix(path.suffix + ".tmp")

        try:

            with tmp_path.open(
                "w",
                encoding="utf-8",
            ) as stream:

                yaml.safe_dump(
                    data,
                    stream,
                    default_flow_style=False,
                    sort_keys=False,
                )

            tmp_path.replace(path)

            logger.info(
                "Saved configuration %s",
                path,
            )

        except Exception as exc:

            logger.exception(
                "Failed saving configuration."
            )

            raise ConfigSaveError(path) from exc
