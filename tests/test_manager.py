import pytest

from src.config.manager import ConfigManager
from src.config.exceptions import ConfigKeyError


@pytest.fixture
def manager():
    return ConfigManager()


def test_exists(manager):
    assert manager.exists("system")


def test_list_configs(manager):
    configs = manager.list_configs()

    assert "system" in configs
    assert "user" in configs
    assert "network" in configs
    assert "security" in configs
    assert "ai" in configs


def test_get(manager):
    config = manager.get("system")

    assert "system" in config


def test_get_value(manager):
    hostname = manager.get_value(
        "system",
        "hostname",
    )

    assert hostname == "AgenticOS"


def test_snapshot(manager):
    snapshot = manager.snapshot()

    assert "system" in snapshot
    assert "user" in snapshot


def test_invalid_config(manager):
    with pytest.raises(ConfigKeyError):
        manager.get("invalid")


def test_invalid_key(manager):
    with pytest.raises(ConfigKeyError):
        manager.get_value(
            "system",
            "invalid_key",
        )


def test_reload(manager):
    manager.reload("system")

    assert (
        manager.get_value(
            "system",
            "hostname",
        )
        == "AgenticOS"
    )
def test_set_value(manager):
    """
    Test updating a configuration value in memory.
    """

    original = manager.get_value(
        "system",
        "hostname",
    )

    manager.set_value(
        "system",
        "hostname",
        "AgenticOS-Test",
    )

    assert (
        manager.get_value(
            "system",
            "hostname",
        )
        == "AgenticOS-Test"
    )

    # Restore original value
    manager.set_value(
        "system",
        "hostname",
        original,
    )


def test_save(manager):
    """
    Test saving a configuration.
    """

    original = manager.get_value(
        "system",
        "hostname",
    )

    manager.set_value(
        "system",
        "hostname",
        "AgenticOS-Test",
    )

    manager.save("system")

    manager.reload("system")

    assert (
        manager.get_value(
            "system",
            "hostname",
        )
        == "AgenticOS-Test"
    )

    # Restore original configuration
    manager.set_value(
        "system",
        "hostname",
        original,
    )

    manager.save("system")


def test_reset(manager):
    """
    Test restoring defaults.
    """

    manager.set_value(
        "system",
        "hostname",
        "BrokenSystem",
    )

    manager.save("system")

    manager.reset("system")

    assert (
        manager.get_value(
            "system",
            "hostname",
        )
        == "AgenticOS"
    )
