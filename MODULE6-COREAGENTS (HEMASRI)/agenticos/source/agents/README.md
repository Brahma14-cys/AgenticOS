# AgenticOS Core Agents — Integration Guide (Day 3)

This directory contains Hema Shri's Day 3 event-driven core agents. Every agent inherits from `BaseAgent` and communicates purely through `AgentMessage` blocks over the Agent Bus.

---

## 1. Event-Driven Design and Coupling

Every agent is completely decoupled from the others:
- **No Direct Imports**: The `IntentAgent` has **zero imports** referencing other agents' API classes.
- **Asynchronous Orchestration**: All requests are routed over the Agent Bus via `self.publish(...)`. For synchronous blocking workflows (e.g. Security authorization, File search), the Intent Agent suspends execution locally and waits on a thread-safe correlation queue, resuming when a reply carrying the matching `correlation_id` (the request's `message_id`) arrives.
- **Standard Contracts**: All communication uses standard `AgentMessage` objects and centralized events defined in `source/agents/common/events.py`.

---

## 2. Registration and Integration Guide

Teammates working on the **Agent Bus (Moulya)**, **Agentic Core (Abhiram)**, and **AI Scheduler (Jeremy)** can integrate these agents without modifying Hema's source code by observing the following guidelines:

### A. Bus Integration (Moulya)
Each agent registers automatically with your bus upon calling `.start()`.
- **Register Hook**: Your bus must implement `.register(agent: BaseAgent)` to save the running agent reference by `.name`.
- **Unregister Hook**: Your bus must implement `.unregister(name: str)` to remove the agent from routing table when stopped.
- **Publish Hook**: When an agent sends a message, it calls `self.bus.publish(message)`. Your bus must route this by reading the `destination` attribute and invoking `destination_agent.receive(message)`.
- **Heartbeat Hook**: The agent's heartbeat manager invokes `self.bus.heartbeat(agent_name)` and publishes `BUS_HEARTBEAT` events to `"agent_bus"` every 5 seconds.

### B. Core Service Integration (Abhiram)
The Agentic Core Service controls the lifecycle of these microservices:
- Instantiation:
  ```python
  from source.agents.intent.api import IntentAgent
  from source.agents.memory.api import MemoryAgent
  # ...
  intent = IntentAgent(bus=agent_bus)
  memory = MemoryAgent(bus=agent_bus)
  ```
- Startup:
  Call `agent.start()` on each agent. This spins up their event loop thread and registers them to the bus.
- Shutdown:
  Call `agent.stop()` on each agent for a graceful shutdown (joins the worker threads and unregisters cleanly).

### C. Scheduler Integration (Jeremy)
The AI Scheduler can receive system events or publish directives directly:
- **Subscribing to Telemetry**: Listen for CPU, Memory, or Disk telemetry alerts emitted by other agents or monitors.
- **Publishing Priority Changes**: Publish priority events directly to the bus, which agents can log or listen to.

---

## 3. Verifying the Multi-Agent Workflows

A complete multi-agent integration test script is located in `tests/multi_agent_integration_test.py` and verifies all Hema workflows in-memory:

```bash
# From project root
$env:PYTHONPATH="."
python tests/multi_agent_integration_test.py
```
This script proves that:
1. Intent -> Application (calculator launch) resolves correctly.
2. Intent -> File -> Memory (storing a file and searching) returns the file location.
3. Intent -> Security (blocking sensitive operations) works reliably.
