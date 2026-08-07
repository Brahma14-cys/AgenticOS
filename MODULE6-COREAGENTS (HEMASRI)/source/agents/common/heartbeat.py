"""
AgenticOS
Heartbeat Manager

Author : Hema Shri
Day 3

Provides heartbeat functionality for all agents.
"""

from __future__ import annotations

import threading
import time
from typing import Optional

from source.agents.common.message import AgentMessage


class HeartbeatManager:
    """
    Sends periodic heartbeat messages to Agent Bus.

    Every BaseAgent owns one HeartbeatManager.
    """

    def __init__(
        self,
        agent_name: str,
        bus,
        interval: int = 5
    ):

        self.agent_name = agent_name
        self.bus = bus

        self.interval = interval

        self.running = False

        self.thread: Optional[threading.Thread] = None

    # --------------------------------------------------

    def start(self):

        if self.running:
            return

        self.running = True

        self.thread = threading.Thread(

            target=self._run,

            daemon=True

        )

        self.thread.start()

    # --------------------------------------------------

    def stop(self):

        self.running = False

        if self.thread:

            self.thread.join(timeout=2)

    # --------------------------------------------------

    def _run(self):

        while self.running:

            try:

                if self.bus:

                    message = AgentMessage(

                        source=self.agent_name,

                        destination="agent_bus",

                        event="BUS_HEARTBEAT",

                        payload={

                            "agent": self.agent_name,

                            "status": "RUNNING",

                            "timestamp": time.time()

                        }

                    )

                    self.bus.publish(message)

            except Exception:

                # Never stop heartbeat because of exceptions
                pass

            time.sleep(self.interval)