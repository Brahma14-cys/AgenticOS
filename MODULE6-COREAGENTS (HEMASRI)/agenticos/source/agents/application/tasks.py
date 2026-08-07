"""
tasks.py
Business logic for the Application Agent: resolving a spoken/typed
application name to a real executable and launching/closing it.

Design note: this agent never *fakes* success. If a named application has
no matching executable on PATH, `launch()` raises ApplicationNotFoundError
instead of pretending the app opened - the same "report honestly" principle
used by the File Agent's sandboxing. On a full AgenticOS desktop install
(see source/linux/packages.list) the common aliases below resolve to real
GUI binaries; in a minimal/headless environment they may correctly report
as not installed.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional

from .config import AgentConfig, DEFAULT_CONFIG


class ApplicationAgentError(Exception):
    """Base exception for all Application Agent errors."""


class ApplicationNotFoundError(ApplicationAgentError):
    """Raised when no known executable exists for the requested application."""


class ApplicationNotRunningError(ApplicationAgentError):
    """Raised when asked to close/inspect an application that isn't running."""


@dataclass
class AppDescriptor:
    """A known application: its display name and candidate executables."""

    display_name: str
    executables: List[str]


@dataclass
class RunningApp:
    """Bookkeeping for a process this agent has launched."""

    display_name: str
    executable: str
    pid: int
    launched_at: str
    process: "subprocess.Popen" = field(repr=False)

    def to_dict(self) -> Dict[str, object]:
        return {
            "display_name": self.display_name,
            "executable": self.executable,
            "pid": self.pid,
            "launched_at": self.launched_at,
            "is_alive": self.process.poll() is None,
        }


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# Aliases a user might say, mapped to the real candidate binaries to try,
# in preference order, and the display name used in responses.
# Covers common Linux desktop apps as well as Windows/macOS equivalents so
# the same alias table behaves sensibly across the platforms in Day 1's
# environment matrix (Ubuntu, WSL2, etc.).
DEFAULT_APP_REGISTRY: Dict[str, AppDescriptor] = {
    "calculator": AppDescriptor("Calculator", ["gnome-calculator", "kcalc", "galculator", "mate-calc", "xcalc", "calc"]),
    "calc": AppDescriptor("Calculator", ["gnome-calculator", "kcalc", "galculator", "mate-calc", "xcalc", "calc"]),
    "browser": AppDescriptor("Browser", ["firefox", "google-chrome", "chromium-browser", "chromium"]),
    "chrome": AppDescriptor("Chrome", ["google-chrome", "google-chrome-stable", "chromium-browser", "chromium"]),
    "firefox": AppDescriptor("Firefox", ["firefox"]),
    "terminal": AppDescriptor("Terminal", ["gnome-terminal", "konsole", "xfce4-terminal", "xterm"]),
    "text editor": AppDescriptor("Text Editor", ["gedit", "kate", "featherpad", "nano"]),
    "editor": AppDescriptor("Text Editor", ["gedit", "kate", "featherpad", "nano"]),
    "notepad": AppDescriptor("Text Editor", ["gedit", "kate", "featherpad", "nano"]),
    "file manager": AppDescriptor("File Manager", ["nautilus", "dolphin", "pcmanfm", "thunar"]),
    "files": AppDescriptor("File Manager", ["nautilus", "dolphin", "pcmanfm", "thunar"]),
    "code": AppDescriptor("VS Code", ["code", "code-insiders"]),
    "vs code": AppDescriptor("VS Code", ["code", "code-insiders"]),
    "vscode": AppDescriptor("VS Code", ["code", "code-insiders"]),
    "settings": AppDescriptor("System Settings", ["gnome-control-center", "systemsettings5"]),
    "task manager": AppDescriptor("Task Manager", ["gnome-system-monitor", "ksysguard", "xfce4-taskmanager"]),
}


class ApplicationManager:
    """
    Resolves application aliases to real executables and manages their
    lifecycle (launch / close / list) for the current AgenticOS session.
    """

    def __init__(
        self,
        config: AgentConfig = DEFAULT_CONFIG,
        logger: Optional[logging.Logger] = None,
        registry: Optional[Dict[str, AppDescriptor]] = None,
    ) -> None:
        self.config = config
        self.logger = logger or logging.getLogger(config.agent_name)
        self.registry: Dict[str, AppDescriptor] = registry or DEFAULT_APP_REGISTRY
        self._running: Dict[str, RunningApp] = {}

    # -- resolution ------------------------------------------------------------

    def resolve(self, name: str) -> AppDescriptor:
        """
        Turn a user-spoken alias into an AppDescriptor. Unknown aliases are
        treated as a literal executable name so `launch("htop")` still works
        even though "htop" has no registry entry.
        """
        key = name.strip().lower()
        if key in self.registry:
            return self.registry[key]
        return AppDescriptor(display_name=name.strip().title() or name, executables=[key])

    def find_executable(self, descriptor: AppDescriptor) -> Optional[str]:
        """Return the first candidate executable found on PATH, if any."""
        for candidate in descriptor.executables:
            resolved = shutil.which(candidate)
            if resolved:
                return resolved
        return None

    def is_installed(self, name: str) -> bool:
        return self.find_executable(self.resolve(name)) is not None

    # -- lifecycle ---------------------------------------------------------------

    def launch(self, name: str) -> RunningApp:
        """
        Launch an application by alias or executable name.

        Raises ApplicationNotFoundError if no matching binary exists on
        PATH. Never fabricates success - a missing binary is reported as
        missing, matching the sandboxing philosophy used elsewhere in
        Module 6.
        """
        descriptor = self.resolve(name)
        executable = self.find_executable(descriptor)
        if executable is None:
            self.logger.warning("Application not found: '%s' (tried %s)", name, descriptor.executables)
            raise ApplicationNotFoundError(
                f"'{descriptor.display_name}' is not installed on this system."
            )

        process = subprocess.Popen(
            [executable],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )

        # Give fast-failing GUI binaries (e.g. no display server available)
        # a brief moment to crash so we don't report success on a process
        # that immediately died.
        time.sleep(self.config.launch_grace_period)
        if process.poll() is not None and process.returncode != 0:
            self.logger.warning(
                "'%s' exited immediately (code=%s) - likely no display server available",
                executable, process.returncode,
            )
            raise ApplicationNotFoundError(
                f"'{descriptor.display_name}' failed to start (exit code {process.returncode})."
            )

        running = RunningApp(
            display_name=descriptor.display_name,
            executable=executable,
            pid=process.pid,
            launched_at=_now(),
            process=process,
        )
        self._running[descriptor.display_name.lower()] = running
        self.logger.info("Launched %s (pid=%d, exe=%s)", descriptor.display_name, process.pid, executable)
        return running

    def close(self, name: str) -> None:
        """Terminate a previously launched application."""
        key = self.resolve(name).display_name.lower()
        running = self._running.get(key)
        if running is None or running.process.poll() is not None:
            raise ApplicationNotRunningError(f"'{name}' is not currently running.")
        running.process.terminate()
        try:
            running.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            running.process.kill()
        del self._running[key]
        self.logger.info("Closed %s (pid=%d)", running.display_name, running.pid)

    def list_running(self) -> List[RunningApp]:
        """Return currently tracked running applications, pruning dead ones."""
        alive = {}
        for key, running in self._running.items():
            if running.process.poll() is None:
                alive[key] = running
        self._running = alive
        return list(alive.values())
