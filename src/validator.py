"""
Configuration Validator.

Validates configuration dictionaries against JSON Schema definitions.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import json
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from .exceptions import (
    ConfigFileNotFoundError,
    ConfigValidationError,
)

from .logger import get_logger

logger = get_logger(__name__)


class ConfigValidator:
    """
    Validates configuration files against JSON Schema.
    """

    SCHEMA_DIRECTORY = Path("schemas")

    @classmethod
    def validate(
        cls,
        config_name: str,
        config_data: dict[str, Any],
    ) -> None:
        """
        Validate a configuration dictionary.

        Parameters
        ----------
        config_name
            Name of the configuration (system, user, etc.)

        config_data
            Parsed YAML dictionary.

        Raises
        ------
        ConfigValidationError
            If validation fails.
        """

        schema_path = cls.SCHEMA_DIRECTORY / f"{config_name}.schema.json"

        logger.info("Validating '%s' configuration", config_name)

        if not schema_path.exists():
            raise ConfigFileNotFoundError(schema_path)

        with schema_path.open(
            "r",
            encoding="utf-8",
        ) as file:

            schema = json.load(file)

        validator = Draft202012Validator(schema)

        errors = sorted(
            validator.iter_errors(config_data),
            key=lambda e: list(e.absolute_path),
        )

        if errors:

            message = cls._format_errors(errors)

            logger.error(message)

            raise ConfigValidationError(message)

        logger.info("Validation successful.")

    @staticmethod
    def _format_errors(
        errors: list[ValidationError],
    ) -> str:
        """
        Convert validation errors into readable text.
        """

        formatted = []

        for error in errors:

            location = (
                ".".join(str(p) for p in error.absolute_path)
                or "root"
            )

            formatted.append(
                f"{location}: {error.message}"
            )

        return "\n".join(formatted)
