"""
tasks.py
Business logic for the File Agent: sandboxed filesystem operations built
entirely on pathlib.
"""

from __future__ import annotations

import fnmatch
import logging
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from .config import AgentConfig, DEFAULT_CONFIG


class FileAgentError(Exception):
    """Base exception for all File Agent errors."""


class PathEscapesWorkspaceError(FileAgentError):
    """Raised when a requested path resolves outside the sandboxed workspace."""


class FileAgentNotFoundError(FileAgentError):
    """Raised when a target file or directory does not exist."""


class FileAlreadyExistsError(FileAgentError):
    """Raised when creating a file that already exists without overwrite."""


@dataclass
class FileInfo:
    """Metadata snapshot for a single file or directory."""

    name: str
    path: str
    is_dir: bool
    size_bytes: int
    modified: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "path": self.path,
            "is_dir": self.is_dir,
            "size_bytes": self.size_bytes,
            "modified": self.modified,
        }


class FileManager:
    """
    Performs all filesystem operations for the File Agent, sandboxed to
    `config.workspace_dir` so a misclassified command or malicious path
    can never touch anything outside AgenticOS-managed storage.
    """

    def __init__(self, config: AgentConfig = DEFAULT_CONFIG, logger: Optional[logging.Logger] = None) -> None:
        self.config = config
        self.logger = logger or logging.getLogger(config.agent_name)
        self.config.workspace_dir.mkdir(parents=True, exist_ok=True)

    # -- sandboxing --------------------------------------------------------------

    def _resolve(self, relative_path: str) -> Path:
        """
        Resolve a user-supplied path against the workspace root and verify
        it does not escape the sandbox. Blocks '..' traversal, absolute
        path injection, and symlink escapes.
        """
        candidate = (self.config.workspace_dir / relative_path).resolve()
        try:
            candidate.relative_to(self.config.workspace_dir)
        except ValueError as exc:
            raise PathEscapesWorkspaceError(
                f"'{relative_path}' resolves outside the workspace sandbox"
            ) from exc
        return candidate

    @staticmethod
    def _info(path: Path) -> FileInfo:
        stat = path.stat()
        modified = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
        return FileInfo(
            name=path.name,
            path=str(path),
            is_dir=path.is_dir(),
            size_bytes=stat.st_size if path.is_file() else 0,
            modified=modified,
        )

    # -- core operations -----------------------------------------------------------

    def create_file(self, relative_path: str, overwrite: bool = False) -> FileInfo:
        """Create a new empty file. Raises FileAlreadyExistsError unless overwrite=True."""
        path = self._resolve(relative_path)
        if path.exists() and not overwrite:
            raise FileAlreadyExistsError(f"'{relative_path}' already exists")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(exist_ok=True)
        self.logger.info("Created file: %s", path)
        return self._info(path)

    def write_file(self, relative_path: str, content: str, append: bool = False) -> FileInfo:
        """Write (or append) text content to a file, creating it if needed."""
        path = self._resolve(relative_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if append else "w"
        with path.open(mode, encoding="utf-8") as handle:
            handle.write(content)
        self.logger.info("Wrote %d chars to %s (append=%s)", len(content), path, append)
        return self._info(path)

    def read_file(self, relative_path: str) -> str:
        """Read and return the full text content of a file."""
        path = self._resolve(relative_path)
        if not path.exists() or not path.is_file():
            raise FileAgentNotFoundError(f"'{relative_path}' does not exist")
        return path.read_text(encoding="utf-8")

    def delete_file(self, relative_path: str) -> None:
        """Delete a file, or a directory (recursively) if the target is one."""
        path = self._resolve(relative_path)
        if not path.exists():
            raise FileAgentNotFoundError(f"'{relative_path}' does not exist")
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        self.logger.info("Deleted: %s", path)

    def rename(self, relative_path: str, new_name: str) -> FileInfo:
        """Rename a file/directory in place, keeping it in the same parent dir."""
        path = self._resolve(relative_path)
        if not path.exists():
            raise FileAgentNotFoundError(f"'{relative_path}' does not exist")
        destination = path.parent / new_name
        self._resolve(str(destination.relative_to(self.config.workspace_dir)))
        path.rename(destination)
        self.logger.info("Renamed %s -> %s", path, destination)
        return self._info(destination)

    def move(self, source_relative: str, destination_relative: str) -> FileInfo:
        """Move a file/directory to a new location within the workspace."""
        source = self._resolve(source_relative)
        destination = self._resolve(destination_relative)
        if not source.exists():
            raise FileAgentNotFoundError(f"'{source_relative}' does not exist")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(destination))
        self.logger.info("Moved %s -> %s", source, destination)
        return self._info(destination)

    def copy(self, source_relative: str, destination_relative: str) -> FileInfo:
        """Copy a file/directory to a new location within the workspace."""
        source = self._resolve(source_relative)
        destination = self._resolve(destination_relative)
        if not source.exists():
            raise FileAgentNotFoundError(f"'{source_relative}' does not exist")
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, destination, dirs_exist_ok=True)
        else:
            shutil.copy2(source, destination)
        self.logger.info("Copied %s -> %s", source, destination)
        return self._info(destination)

    def list_directory(self, relative_path: str = ".") -> List[FileInfo]:
        """List immediate contents of a directory within the workspace."""
        path = self._resolve(relative_path)
        if not path.exists() or not path.is_dir():
            raise FileAgentNotFoundError(f"'{relative_path}' is not a directory")
        return sorted((self._info(item) for item in path.iterdir()), key=lambda info: info.name)

    def search(self, pattern: str, relative_path: str = ".") -> List[FileInfo]:
        """Recursively search for files whose name contains `pattern`."""
        root = self._resolve(relative_path)
        if not root.exists():
            raise FileAgentNotFoundError(f"'{relative_path}' does not exist")
        needle = pattern.lower()
        matches: List[FileInfo] = []
        for item in root.rglob("*"):
            if fnmatch.fnmatch(item.name.lower(), f"*{needle}*"):
                matches.append(self._info(item))
        return sorted(matches, key=lambda info: info.name)

    def file_info(self, relative_path: str) -> FileInfo:
        """Return metadata for a single file or directory."""
        path = self._resolve(relative_path)
        if not path.exists():
            raise FileAgentNotFoundError(f"'{relative_path}' does not exist")
        return self._info(path)
