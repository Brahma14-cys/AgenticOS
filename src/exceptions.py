"""
Custom exception hierarchy for the AgenticOS Configuration Module.

All configuration-related exceptions should inherit from
ConfigError so that callers can handle them uniformly.
"""


class ConfigError(Exception):
    """
    Base exception for all configuration errors.
    """


class ConfigFileNotFoundError(ConfigError):
    """
    Raised when a configuration file does not exist.
    """


class ConfigLoadError(ConfigError):
    """
    Raised when a configuration file cannot be parsed.
    """


class ConfigValidationError(ConfigError):
    """
    Raised when configuration data fails validation.
    """


class ConfigSaveError(ConfigError):
    """
    Raised when configuration data cannot be written to disk.
    """


class ConfigKeyError(ConfigError):
    """
    Raised when a requested configuration key does not exist.
    """
