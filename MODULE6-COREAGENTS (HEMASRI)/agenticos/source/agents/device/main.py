"""
main.py
Entry point for the Device Agent.

AgenticOS v0.1 Alpha - Module 6 (Core Agents)
Satisfies AGENT-104: "Detect hardware" -> CPU / RAM / GPU.

Usage (run from the AgenticOS project root):
    python -m source.agents.device.main            # interactive REPL
    python -m source.agents.device.main --demo      # built-in demo
"""

from __future__ import annotations

import sys

from .api import DeviceAgentAPI
from .config import DEFAULT_CONFIG
from .tasks import DeviceAgentError


def run_demo(agent: DeviceAgentAPI) -> None:
    """Report hardware and individual CPU/RAM/Disk metrics."""
    print(f"\n{'=' * 60}\nAgenticOS Device Agent - Demo Mode\n{'=' * 60}")

    print("Detect hardware ->")
    print(agent.detect_hardware())
    print()
    print(agent.get_cpu_usage())
    print(agent.get_memory_usage())
    print(agent.get_disk_usage())
    print("status ->", agent.health_check())
    print(f"{'-' * 60}\n")


def run_repl(agent: DeviceAgentAPI) -> None:
    """
    Interactive loop.
    Commands: hardware | cpu | memory | disk | status | exit
    """
    print(f"\n{'=' * 60}")
    print("AgenticOS Device Agent - Interactive Mode")
    print("hardware | cpu | memory | disk | status | exit")
    print(f"{'=' * 60}\n")

    while True:
        try:
            raw = input("device> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not raw:
            continue
        try:
            if raw in {"exit", "quit"}:
                break
            elif raw == "status":
                print(agent.health_check())
            elif raw in {"hardware", "detect hardware"}:
                print(agent.detect_hardware())
            elif raw == "cpu":
                print(agent.get_cpu_usage())
            elif raw == "memory":
                print(agent.get_memory_usage())
            elif raw == "disk":
                print(agent.get_disk_usage())
            else:
                print("Unrecognized command. Type a supported command or 'exit'.")
        except DeviceAgentError as exc:
            print(f"Error: {exc}")


def main() -> int:
    agent = DeviceAgentAPI(config=DEFAULT_CONFIG)
    agent.start()
    try:
        if "--demo" in sys.argv:
            run_demo(agent)
        else:
            run_repl(agent)
    finally:
        agent.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
