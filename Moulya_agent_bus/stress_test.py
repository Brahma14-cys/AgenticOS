import time

from source.bus.agent_bus import AgentBus
from source.agents.common.message import AgentMessage


class DummyAgent:

    def __init__(self, name):
        self.name = name
        

    def receive(self, message):
        self.last_message = message


bus = AgentBus()
bus.debug = False

sender = DummyAgent("sender")
receiver = DummyAgent("receiver")

bus.register(sender)
bus.register(receiver)

print("=" * 50)
print("BUS-401 : MESSAGE FLOOD TEST")
print("=" * 50)

start = time.perf_counter()

for i in range(1000):

    msg = AgentMessage(

        source="sender",

        destination="receiver",

        event="TEST_EVENT",

        payload={"count": i}
    )

    bus.publish(msg)

end = time.perf_counter()

print()

print("Messages Sent :", bus.sent_count)
print("Messages Received :", bus.received_count)

print()

print("Total Time :", round(end-start,4),"seconds")

print()

print("=" * 50)
print("BUS-402 : LATENCY TEST")
print("=" * 50)

bus.sent_count = 0
bus.received_count = 0

latencies = []

for i in range(100):

    msg = AgentMessage(

        source="sender",

        destination="receiver",

        event="LATENCY"
    )

    send_time = time.perf_counter()

    bus.publish(msg)

    receive_time = time.perf_counter()

    latency = (receive_time-send_time)*1000

    latencies.append(latency)

average = sum(latencies)/len(latencies)

print()

print("Average Latency :", round(average,3),"ms")

print()

print("=" * 50)
print("BUS-403 : FAILURE HANDLING")
print("=" * 50)

invalid = {

    "event":None

}

bus.send_raw_message(

    "sender",

    "receiver",

    invalid

)

print()

print("Error Log")

for error in bus.error_log:

    print(error)