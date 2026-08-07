"""
config.py — Configuration loader for AgenticOS Core

Reads configs/agentic.conf (INI-style) and exposes a simple
Config object the rest of the core services can pull settings from.
"""

import configparser
import os

DEFAULT_CONFIG_PATH = os.path.join("configs", "agentic.conf")

DEFAULTS = {
    "core": {
        "service_name": "agentic-core",
        "version": "0.1.0-alpha",
        "log_level": "INFO",
        "health_check_interval": "5",   # seconds
    },
    "services": {
        "enabled": "resource_monitor,agent_bus",
    },
}


class Config:
    """Loads and exposes AgenticOS configuration."""

    def __init__(self, path: str = DEFAULT_CONFIG_PATH):
        self.path = path
        self.parser = configparser.ConfigParser()
        self.parser.read_dict(DEFAULTS)  # seed with safe defaults first

        if os.path.exists(path):
            self.parser.read(path)
            self.loaded_from_file = True
        else:
            # First-run safety net: create a config file with defaults
            # so the service never fails to start due to a missing file.
            self.loaded_from_file = False
            self._write_default_file()

    def _write_default_file(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        with open(self.path, "w") as f:
            self.parser.write(f)

    def get(self, section: str, key: str, fallback=None):
        return self.parser.get(section, key, fallback=fallback)

    def getint(self, section: str, key: str, fallback=None):
        return self.parser.getint(section, key, fallback=fallback)

    def enabled_services(self):
        raw = self.get("services", "enabled", fallback="")
        return [s.strip() for s in raw.split(",") if s.strip()]

    def __repr__(self):
        return f"<Config path={self.path} loaded_from_file={self.loaded_from_file}>"


if __name__ == "__main__":
    cfg = Config()
    print(cfg)
    print("Enabled services:", cfg.enabled_services())
