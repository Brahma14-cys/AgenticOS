import time
from .message import Message
from .registry import AgentRegistry
from .queue import EventQueue


class AgentBus:
    """
    Central communication bus for AgenticOS.

    Day 1:
        - Agent Registration
        - Message Transfer

    Day 2:
        - Queue
        - Broadcast
        - Raw Message Validation

    Day 3:
        - Integration with BaseAgent
        - register()
        - unregister()
        - publish()
        - heartbeat()
    """

    def __init__(self):
        self.registry = AgentRegistry()
        self.queue = EventQueue()

        # Day 2
        self.error_log = []

        # Day 3
        self.agent_objects = {}
        self.heartbeats = {}

        self.sent_count = 0
        self.received_count = 0
        self.debug = True

    ####################################################################
    # DAY 1
    ####################################################################

    def register_agent(self, agent_id, handler=None):
        return self.registry.register(agent_id, handler)

    ####################################################################
    # DAY 3
    ####################################################################

    def register(self, agent):
        """
        Register BaseAgent object.
        Called automatically by:
            self.bus.register(self)
        """

        self.agent_objects[agent.name] = agent
        self.register_agent(agent.name)

        print(f"Agent Registered: {agent.name}")

    def unregister(self, agent_name):
        """
        Remove an agent from the bus.
        """

        self.agent_objects.pop(agent_name, None)

        # Remove from registry if possible
        try:
            self.registry.unregister(agent_name)
        except AttributeError:
            pass

        print(f"Agent Unregistered: {agent_name}")

    def heartbeat(self, agent_name):
        """
        Receive heartbeat from agents.
        """

        self.heartbeats[agent_name] = time.time()

        print(f"Heartbeat received from {agent_name}")

    def publish(self, message):
        """
        Route an AgentMessage to its destination.
        """

        destination = message.destination

        # Messages intended for the bus itself
        if destination == "agent_bus":
            if message.event != "BUS_HEARTBEAT":
                 print(f"Bus Event Received: {message.event}")

            self.heartbeat(message.source)
            return

        # Broadcast
        if destination == "*":
            for agent in self.agent_objects.values():
                agent.receive(message)
                self.sent_count += 1
                self.received_count += 1

            print("Broadcast Delivered")
            return

        # Normal routing
        receiver = self.agent_objects.get(destination)

        if receiver:
            receiver.receive(message)

            self.sent_count += 1
            self.received_count += 1

            if self.debug:
                 print(f"Message Routed -> {destination}")
            if self.debug:
                 print(f"Message Routed -> {destination}")

        else:
            print(f"Destination '{destination}' not found")

    ####################################################################
    # DAY 1
    ####################################################################

    def send_message(self, sender, receiver, msg_type, payload=None):
        msg = Message(sender, receiver, msg_type, payload)
        self.queue.push(msg, [receiver])

        print("Message Delivered")

        return msg

    def receive_message(self, agent_id):
        msg = self.queue.pop_for(agent_id)

        if msg:
            print("Message Received")

        return msg

    ####################################################################
    # DAY 2
    ####################################################################

    def broadcast(self, sender, msg_type, payload=None):
        msg = Message(sender, "*", msg_type, payload)

        targets = self.registry.list_agents()

        self.queue.push(msg, targets)

        print(f"Broadcast sent to: {', '.join(targets)}")

        return msg

    def queue_size(self):
        return self.queue.size()

    def send_raw_message(self, sender, receiver, raw_data):
        """
        Accept raw incoming data and validate it before routing.
        """

        if not isinstance(raw_data, dict):

            error_note = (
                f"Rejected message from '{sender}' to '{receiver}' - "
                f"data is not a dictionary."
            )

            self.error_log.append(error_note)

            print("Message rejected")
            print("Error logged")

            return None

        msg_type = raw_data.get("type") or raw_data.get("event")

        if not msg_type:

            error_note = (
                f"Rejected message from '{sender}' to '{receiver}' - "
                f"invalid or missing 'type'/'event'. "
                f"Data received: {raw_data}"
            )

            self.error_log.append(error_note)

            print("Message rejected")
            print("Error logged")

            return None

        return self.send_message(
            sender,
            receiver,
            msg_type,
            raw_data
        )   