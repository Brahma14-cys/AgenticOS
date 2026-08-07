import pytest

from src.config.loader import ConfigLoader
from src.config.validator import ConfigValidator
from src.config.exceptions import ConfigValidationError


def test_valid_system_config():
    config = ConfigLoader.load("config/system.yaml")

    ConfigValidator.validate(
        "system",
        config,
    )


def test_invalid_hostname_type():
    config = ConfigLoader.load("config/system.yaml")

    config["system"]["hostname"] = 123

    with pytest.raises(ConfigValidationError):
        ConfigValidator.validate(
            "system",
            config,
        )


def test_missing_required_field():
    config = ConfigLoader.load("config/system.yaml")

    del config["system"]["hostname"]

    with pytest.raises(ConfigValidationError):
        ConfigValidator.validate(
            "system",
            config,
        )


def test_invalid_debug_type():
    config = ConfigLoader.load("config/system.yaml")

    config["system"]["debug"] = "true"

    with pytest.raises(ConfigValidationError):
        ConfigValidator.validate(
            "system",
            config,
        )
