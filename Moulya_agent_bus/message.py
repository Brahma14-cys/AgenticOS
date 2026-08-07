import uuid
import time


class Message:
    """
    Standard message format for all agent-to-agent communication
    across AgenticOS. Every message sent through the Agent Bus
    must follow this shape.
    """

    def __init__(self, sender, receiver, msg_type, payload=None):
        self.id = str(uuid.uuid4())      # unique ID for this message
        self.sender = sender              # who sent it, e.g. "resource_agent"
        self.receiver = receiver          # who it's for, e.g. "scheduler_agent" or "*" for broadcast
        self.type = msg_type              # e.g. "CPU_ALERT", "REQUEST", "RESPONSE"
        self.payload = payload or {}      # the actual data being carried
        self.timestamp = time.time()      # when it was created

    def to_dict(self):
        return {
            "id": self.id,
            "sender": self.sender,
            "receiver": self.receiver,
            "type": self.type,
            "payload": self.payload,
            "timestamp": self.timestamp,
        }

    def __repr__(self):
        return f"Message(sender={self.sender}, receiver={self.receiver}, type={self.type}, payload={self.payload})"
