"""
AgenticOS
Base Agent

Author: Hema Shri
Day 3

Every Agent in AgenticOS must inherit BaseAgent.

Provides

• Registration
• Event loop
• Logging
• Heartbeat
• Graceful shutdown
• Message handling
"""

from __future__ import annotations

import threading
import queue
import time
import uuid
import logging
from source.agents.common.heartbeat import HeartbeatManager
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any

from source.agents.common.message import AgentMessage


class BaseAgent(ABC):
    """
    Parent class of every agent.

    IntentAgent(BaseAgent)
    MemoryAgent(BaseAgent)
    FileAgent(BaseAgent)
    """

    HEARTBEAT_INTERVAL = 5

    def __init__(self,
                 name: str,
                 bus=None):

        self.agent_id = str(uuid.uuid4())

        self.name = name

        self.bus = bus

        self.running = False

        self.message_queue = queue.Queue()

        self.last_heartbeat = time.time()

        self.heartbeat = HeartbeatManager(

            agent_name=self.name,

            bus=self.bus,

            interval=5
        )

        from source.agents.common.logger import get_logger

        self.logger = get_logger(name)

        self.logger.setLevel(logging.INFO)

        formatter = logging.Formatter(
            "[%(asctime)s] %(levelname)s %(name)s: %(message)s"
        )

        console = logging.StreamHandler()
        console.setFormatter(formatter)

        if not self.logger.handlers:
            self.logger.addHandler(console)

        self.worker_thread = threading.Thread(
            target=self._event_loop,
            daemon=True
        )

        self.heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            daemon=True
        )

    ####################################################################
    # Lifecycle
    ####################################################################

    def start(self):

        if self.running:
            return

        self.running = True

        self.logger.info("Starting Agent")

        self.register()

        self.worker_thread.start()

        self.heartbeat.start()

        self.logger.info("Agent Started")

    def stop(self):

        self.running = False

        self.heartbeat.stop()

        self.logger.info("Stopping Agent")

        self.unregister()

    ####################################################################
    # Registration
    ####################################################################

    def register(self):

        if self.bus:

            self.bus.register(self)

            self.logger.info("Registered with Agent Bus")

    def unregister(self):

        if self.bus:

            self.bus.unregister(self.name)

            self.logger.info("Unregistered from Agent Bus")

    ####################################################################
    # Send
    ####################################################################

    def publish(self,
                destination: str,
                event: str,
                payload: Dict[str, Any]):

        if not self.bus:

            self.logger.warning("No Agent Bus")

            return

        msg = AgentMessage(
            source=self.name,
            destination=destination,
            event=event,
            payload=payload
        )

        self.bus.publish(message=msg)

    ####################################################################
    # Receive
    ####################################################################

    def receive(self,
                message: AgentMessage):

        self.message_queue.put(message)

    ####################################################################
    # Event Loop
    ####################################################################

    def _event_loop(self):

        self.logger.info("Event loop started")

        while self.running:

            try:

                message = self.message_queue.get(timeout=1)

                self.logger.info(
                    f"Received {message.event}"
                )

                self.handle_message(message)

            except queue.Empty:

                continue

            except Exception as ex:

                self.logger.exception(ex)

    ####################################################################
    # Heartbeat
    ####################################################################

    def _heartbeat_loop(self):

        while self.running:

            self.last_heartbeat = time.time()

            if self.bus:

                self.bus.heartbeat(
                    self.name
                )

            time.sleep(
                self.HEARTBEAT_INTERVAL
            )

    ####################################################################
    # Health
    ####################################################################

    def health(self):

        return {

            "id": self.agent_id,

            "name": self.name,

            "running": self.running,

            "heartbeat": self.last_heartbeat
        }

    ####################################################################
    # Override
    ####################################################################

    @abstractmethod
    def handle_message(
            self,
            message: AgentMessage):

        """
        Every child agent overrides this.
        """

        pass

    ####################################################################
    # Helper
    ####################################################################

    def info(self, text):

        self.logger.info(text)

    def warning(self, text):

        self.logger.warning(text)

    def error(self, text):

        self.logger.error(text)