from bus.message import Message
from bus.registry import AgentRegistry
from bus.queue import EventQueue


class AgentBus:
    """
    Central communication bus for AgenticOS.
    Day 2 version: registration and queueing logic now live in
    their own files (registry.py, queue.py) and the bus just
    coordinates between them.
    """

    def __init__(self):
        self.registry = AgentRegistry()
        self.queue = EventQueue()

    def register_agent(self, agent_id, handler=None):
        return self.registry.register(agent_id, handler)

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

    def broadcast(self, sender, msg_type, payload=None):
        msg = Message(sender, "*", msg_type, payload)
        targets = self.registry.list_agents()
        self.queue.push(msg, targets)
        print(f"Broadcast sent to: {', '.join(targets)}")
        return msg

    def queue_size(self):
        return self.queue.size()
