class AgentRegistry:
    """
    Keeps track of which agents exist on the Agent Bus and are
    available to send/receive messages. Think of this as the
    phone directory for the bus.
    """

    def __init__(self):
        self._agents = {}   # agent_id -> handler (function to call, optional)

    def register(self, agent_id, handler=None):
        self._agents[agent_id] = handler
        print("Agent Registered")
        print(f"ID: {agent_id}")
        return True

    def unregister(self, agent_id):
        if agent_id in self._agents:
            del self._agents[agent_id]
            return True
        return False

    def is_registered(self, agent_id):
        return agent_id in self._agents

    def list_agents(self):
        return list(self._agents.keys())
