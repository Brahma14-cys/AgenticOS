import pytest

from src.config.loader import ConfigLoader
from src.config.exceptions import (
    ConfigFileNotFoundError,
    ConfigLoadError,
)


def test_load_valid_system():
    config = ConfigLoader.load("config/system.yaml")

    assert isinstance(config, dict)
    assert "system" in config


def test_hostname():
    config = ConfigLoader.load("config/system.yaml")

    assert config["system"]["hostname"] == "AgenticOS"


def test_missing_file():
    with pytest.raises(ConfigFileNotFoundError):
        ConfigLoader.load("config/does_not_exist.yaml")


def test_invalid_extension(tmp_path):
    file = tmp_path / "config.txt"

    file.write_text("hello")

    with pytest.raises(ConfigLoadError):
        ConfigLoader.load(file)


def test_empty_yaml(tmp_path):
    file = tmp_path / "empty.yaml"

    file.write_text("")

    config = ConfigLoader.load(file)

    assert config == {}
