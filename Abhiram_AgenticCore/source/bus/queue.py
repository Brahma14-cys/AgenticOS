class EventQueue:
    """
    Holds messages waiting for delivery. Each agent gets its own
    inbox (a list) so that broadcast messages can be picked up
    independently by every agent, without one agent "stealing"
    the message from another.
    """

    def __init__(self):
        self._inboxes = {}        # agent_id -> list of Message objects waiting
        self._all_messages = []   # full log of every message ever sent (for size/audit)

    def push(self, message, target_agent_ids):
        """Deliver a copy of `message` into the inbox of every agent in target_agent_ids."""
        self._all_messages.append(message)
        for agent_id in target_agent_ids:
            self._inboxes.setdefault(agent_id, []).append(message)

    def pop_for(self, agent_id):
        """Remove and return the oldest waiting message for this agent, or None."""
        inbox = self._inboxes.get(agent_id, [])
        if inbox:
            return inbox.pop(0)
        return None

    def pending_for(self, agent_id):
        """How many messages are still waiting for this agent."""
        return len(self._inboxes.get(agent_id, []))

    def size(self):
        """Total number of messages ever sent through the bus."""
        return len(self._all_messages)
