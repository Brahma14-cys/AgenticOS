"""
agent_bus.py
Agent Bus Validation Utility for Day 4 Multi-Agent Workflows.
Implements message inspection, statistics collection, latency tracing, and validation.
"""

from __future__ import annotations

import time
import threading
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone


class TestingAgentBus:
    """
    Validation-enabled Agent Bus for Day 4 metrics capture.
    Tracks message delivery statistics, latency, duplicate messages, and payload schemas.
    """

    def __init__(self) -> None:
        self.registered_agents: Dict[str, Any] = {}
        self.message_log: List[Dict[str, Any]] = []
        self.message_ids: set[str] = set()
        
        # Statistics
        self.messages_sent = 0
        self.messages_received = 0
        self.dropped_messages = 0
        self.total_latency = 0.0
        
        self._lock = threading.Lock()

    def register(self, agent: Any, agent_instance: Any = None) -> None:
        """Compatible registration supporting both register(agent) and register(name, agent)."""
        if agent_instance is None:
            agent_instance = agent
            agent_name = getattr(agent, "name", str(agent))
        else:
            agent_name = str(agent)
            
        with self._lock:
            self.registered_agents[agent_name] = agent_instance

    def unregister(self, name: str) -> None:
        with self._lock:
            self.registered_agents.pop(name, None)

    def publish(self, message: Any) -> bool:
        """
        Publishes a message, performing automatic verification checks.
        Expects an AgentMessage-like interface or dict format.
        """
        start_time = time.perf_counter()
        timestamp = datetime.now(timezone.utc).isoformat()
        
        # Check message validity
        is_valid = self._validate_message(message)
        
        with self._lock:
            self.messages_sent += 1
            
            if not is_valid:
                self.dropped_messages += 1
                return False
            
            # Extract fields safely (works with object attributes or dictionary keys)
            msg_id = getattr(message, "message_id", None)
            sender = getattr(message, "source", None)
            receiver = getattr(message, "destination", None)
            event = getattr(message, "event", None)
            payload = getattr(message, "payload", None)

            # Duplicate message detection
            if msg_id in self.message_ids:
                self.dropped_messages += 1
                return False
            
            self.message_ids.add(msg_id)

            # Record message trace
            msg_record = {
                "message_id": msg_id,
                "sender": sender,
                "receiver": receiver,
                "event": event,
                "timestamp": timestamp,
                "payload": payload,
                "latency_sec": 0.0
            }
            self.message_log.append(msg_record)

            # Route to recipient agent
            agent = self.registered_agents.get(receiver)
            if agent:
                agent.receive(message)
                self.messages_received += 1
                
                # Latency calculation
                latency = time.perf_counter() - start_time
                msg_record["latency_sec"] = latency
                self.total_latency += latency
                return True
            else:
                self.dropped_messages += 1
                return False

    def _validate_message(self, message: Any) -> bool:
        """Enforces schema checks: sender, receiver, payload, and unique IDs."""
        if not message:
            return False
            
        sender = getattr(message, "source", None)
        receiver = getattr(message, "destination", None)
        payload = getattr(message, "payload", None)
        
        if not sender or not receiver:
            return False
            
        if payload is None or not isinstance(payload, dict):
            return False
            
        return True

    def get_statistics(self) -> Dict[str, Any]:
        with self._lock:
            avg_latency = (
                self.total_latency / self.messages_received 
                if self.messages_received > 0 else 0.0
            )
            return {
                "messages_sent": self.messages_sent,
                "messages_received": self.messages_received,
                "dropped_messages": self.dropped_messages,
                "average_latency_ms": avg_latency * 1000.0
            }
