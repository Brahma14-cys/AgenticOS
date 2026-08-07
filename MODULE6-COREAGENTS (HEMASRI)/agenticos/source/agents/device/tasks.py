"""
tasks.py
Business logic for the Device Agent: hardware detection and live resource
telemetry (CPU / RAM / Disk / GPU), built on psutil plus a best-effort GPU
probe (nvidia-smi, then lspci) that degrades gracefully when neither is
present.
"""

from __future__ import annotations

import logging
import platform
import shutil
import subprocess
from dataclasses import dataclass, field
from typing import Dict, List, Optional

import psutil

from .config import AgentConfig, DEFAULT_CONFIG


class DeviceAgentError(Exception):
    """Base exception for all Device Agent errors."""


class DeviceQueryError(DeviceAgentError):
    """Raised when a hardware metric could not be read from the OS."""


@dataclass
class CpuInfo:
    physical_cores: Optional[int]
    logical_cores: Optional[int]
    usage_percent: float
    frequency_mhz: Optional[float]

    def to_dict(self) -> Dict[str, object]:
        return {
            "physical_cores": self.physical_cores,
            "logical_cores": self.logical_cores,
            "usage_percent": self.usage_percent,
            "frequency_mhz": self.frequency_mhz,
        }


@dataclass
class MemoryInfo:
    total_bytes: int
    available_bytes: int
    used_percent: float

    def to_dict(self) -> Dict[str, object]:
        return {
            "total_bytes": self.total_bytes,
            "available_bytes": self.available_bytes,
            "used_percent": self.used_percent,
            "total_gb": round(self.total_bytes / (1024 ** 3), 2),
            "available_gb": round(self.available_bytes / (1024 ** 3), 2),
        }


@dataclass
class DiskInfo:
    total_bytes: int
    used_bytes: int
    free_bytes: int
    used_percent: float

    def to_dict(self) -> Dict[str, object]:
        return {
            "total_gb": round(self.total_bytes / (1024 ** 3), 2),
            "used_gb": round(self.used_bytes / (1024 ** 3), 2),
            "free_gb": round(self.free_bytes / (1024 ** 3), 2),
            "used_percent": self.used_percent,
        }


@dataclass
class GpuInfo:
    available: bool
    devices: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {"available": self.available, "devices": self.devices}


@dataclass
class HardwareSnapshot:
    system: str
    machine: str
    processor: str
    cpu: CpuInfo
    memory: MemoryInfo
    disk: DiskInfo
    gpu: GpuInfo

    def to_dict(self) -> Dict[str, object]:
        return {
            "system": self.system,
            "machine": self.machine,
            "processor": self.processor,
            "cpu": self.cpu.to_dict(),
            "memory": self.memory.to_dict(),
            "disk": self.disk.to_dict(),
            "gpu": self.gpu.to_dict(),
        }


class DeviceManager:
    """Reads live hardware telemetry for the current machine via psutil."""

    def __init__(self, config: AgentConfig = DEFAULT_CONFIG, logger: Optional[logging.Logger] = None) -> None:
        self.config = config
        self.logger = logger or logging.getLogger(config.agent_name)

    # -- individual metrics --------------------------------------------------------

    def get_cpu_info(self) -> CpuInfo:
        try:
            usage = psutil.cpu_percent(interval=self.config.cpu_sample_seconds)
            freq = psutil.cpu_freq()
            return CpuInfo(
                physical_cores=psutil.cpu_count(logical=False),
                logical_cores=psutil.cpu_count(logical=True),
                usage_percent=usage,
                frequency_mhz=round(freq.current, 1) if freq else None,
            )
        except Exception as exc:  # pragma: no cover - defensive, platform-dependent
            raise DeviceQueryError(f"Failed to read CPU info: {exc}") from exc

    def get_memory_info(self) -> MemoryInfo:
        try:
            vm = psutil.virtual_memory()
            return MemoryInfo(total_bytes=vm.total, available_bytes=vm.available, used_percent=vm.percent)
        except Exception as exc:  # pragma: no cover
            raise DeviceQueryError(f"Failed to read memory info: {exc}") from exc

    def get_disk_info(self) -> DiskInfo:
        try:
            usage = psutil.disk_usage(self.config.disk_root)
            return DiskInfo(
                total_bytes=usage.total,
                used_bytes=usage.used,
                free_bytes=usage.free,
                used_percent=usage.percent,
            )
        except Exception as exc:  # pragma: no cover
            raise DeviceQueryError(f"Failed to read disk info: {exc}") from exc

    def get_gpu_info(self) -> GpuInfo:
        """
        Best-effort GPU detection: try `nvidia-smi` first (works for any
        machine with NVIDIA drivers installed), then fall back to scanning
        `lspci` for VGA/3D controller entries. Returns available=False with
        an empty device list - never an exception - since GPU absence is a
        perfectly normal, expected outcome (e.g. this sandboxed container).
        """
        nvidia_smi = shutil.which("nvidia-smi")
        if nvidia_smi:
            try:
                result = subprocess.run(
                    [nvidia_smi, "--query-gpu=name", "--format=csv,noheader"],
                    capture_output=True, text=True, timeout=5, check=False,
                )
                names = [line.strip() for line in result.stdout.splitlines() if line.strip()]
                if names:
                    return GpuInfo(available=True, devices=names)
            except (subprocess.SubprocessError, OSError) as exc:
                self.logger.debug("nvidia-smi query failed: %s", exc)

        lspci = shutil.which("lspci")
        if lspci:
            try:
                result = subprocess.run([lspci], capture_output=True, text=True, timeout=5, check=False)
                devices = [
                    line.split(":", 2)[-1].strip()
                    for line in result.stdout.splitlines()
                    if "VGA" in line or "3D controller" in line
                ]
                if devices:
                    return GpuInfo(available=True, devices=devices)
            except (subprocess.SubprocessError, OSError) as exc:
                self.logger.debug("lspci query failed: %s", exc)

        return GpuInfo(available=False, devices=[])

    # -- combined snapshot -----------------------------------------------------------

    def detect_hardware(self) -> HardwareSnapshot:
        """Return a full hardware snapshot: CPU, RAM, Disk, and GPU."""
        snapshot = HardwareSnapshot(
            system=platform.system(),
            machine=platform.machine(),
            processor=platform.processor() or platform.machine(),
            cpu=self.get_cpu_info(),
            memory=self.get_memory_info(),
            disk=self.get_disk_info(),
            gpu=self.get_gpu_info(),
        )
        self.logger.info(
            "Hardware detected: cpu=%s%% mem=%s%% disk=%s%% gpu_available=%s",
            snapshot.cpu.usage_percent, snapshot.memory.used_percent,
            snapshot.disk.used_percent, snapshot.gpu.available,
        )
        return snapshot
