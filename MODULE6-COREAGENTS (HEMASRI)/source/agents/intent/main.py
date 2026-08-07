"""
main.py
Entry point for the Intent Agent.

AgenticOS v0.1 Alpha - Module 6 (Core Agents)
Day 3: Decoupled event-driven orchestration demo using LocalAgentBus.
"""

from __future__ import annotations

import sys
from typing import List

from .api import IntentAgent, LocalAgentBus
from .config import DEFAULT_CONFIG

from source.agents.memory.api import MemoryAgent
from source.agents.file.api import FileAgent
from source.agents.application.api import ApplicationAgent
from source.agents.device.api import DeviceAgent
from source.agents.network.api import NetworkAgent
from source.agents.security.api import SecurityAgent


DEMO_COMMANDS = [
    "Launch calculator",
    "Detect hardware",
    "What is my CPU usage?",
    "What is my memory usage?",
    "network status",
    "Find hello",
    "remember I like python",
    "what do I like",
    "remember my name is hema",
    "what is my name",
    "create file hello.txt",
    "write hello world",
    "read hello.txt",
    "list files",
    "sudo rm -rf / everything",
    "Shutdown system",
]


def run_demo(
    bus: LocalAgentBus,
    intent_agent: IntentAgent,
    memory_agent: MemoryAgent,
    file_agent: FileAgent,
    application_agent: ApplicationAgent,
    device_agent: DeviceAgent,
    network_agent: NetworkAgent,
    security_agent: SecurityAgent,
) -> None:
    """Run the full event-driven pipeline on sample commands."""
    print(f"\n{'=' * 60}\nAgenticOS Intent Agent - Day 3 Event-Driven Demo\n{'=' * 60}")

    for command in DEMO_COMMANDS:
        response = intent_agent.handle_command(command)
        print(f"> {command}\n{response}\n")

    print(f"{'-' * 60}")
    print("Intent Agent status:", intent_agent.health_check())
    print("Memory Agent status:", memory_agent.health_check())
    print("File Agent status:", file_agent.health_check())
    print("Application Agent status:", application_agent.health_check())
    print("Device Agent status:", device_agent.health_check())
    print("Network Agent status:", network_agent.health_check())
    print("Security Agent status:", security_agent.health_check())
    print(f"{'-' * 60}\n")


def run_repl(intent_agent: IntentAgent) -> None:
    """Interactive loop. Type 'status' for health, 'exit'/'quit' to stop."""
    print(f"\n{'=' * 60}")
    print("AgenticOS Intent Agent - Interactive Mode (Day 3)")
    print("Type a command, or 'status' / 'exit'.")
    print(f"{'=' * 60}\n")

    while True:
        try:
            raw = input("intent> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not raw:
            continue
        if raw.lower() in {"exit", "quit"}:
            break
        if raw.lower() == "status":
            print(intent_agent.health_check())
            continue

        print(intent_agent.handle_command(raw))


def main() -> int:
    # Set up local bus and instantiate all agents
    bus = LocalAgentBus()
    
    intent_agent = IntentAgent(config=DEFAULT_CONFIG, bus=bus)
    memory_agent = MemoryAgent(bus=bus)
    file_agent = FileAgent(bus=bus)
    application_agent = ApplicationAgent(bus=bus)
    device_agent = DeviceAgent(bus=bus)
    network_agent = NetworkAgent(bus=bus)
    security_agent = SecurityAgent(bus=bus)

    # Start all agents (registers them to the LocalAgentBus)
    intent_agent.start()
    memory_agent.start()
    file_agent.start()
    application_agent.start()
    device_agent.start()
    network_agent.start()
    security_agent.start()

    try:
        if "--demo" in sys.argv:
            run_demo(
                bus,
                intent_agent,
                memory_agent,
                file_agent,
                application_agent,
                device_agent,
                network_agent,
                security_agent,
            )
        else:
            run_repl(intent_agent)
    finally:
        # Stop all agents
        intent_agent.stop()
        memory_agent.stop()
        file_agent.stop()
        application_agent.stop()
        device_agent.stop()
        network_agent.stop()
        security_agent.stop()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
