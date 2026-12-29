"""Run with Mosquitto active and main.py stopped. Uses an in-memory building."""
import argparse
import json
from queue import Queue, Empty
from threading import Event

import paho.mqtt.client as mqtt
from main import simulation_step, load_config, load_building, SimulationClock
from mqtt_bridge import CampusBridge
from mqtt_manager import MQTTManager
from mqtt_messages import command_message


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def check(host, port):
    config = load_config("config.json")
    building = load_building(config)
    config["mqtt"]["publish_every_steps"] = 1
    clock = SimulationClock(8, 5)
    manager = MQTTManager(host, port)
    bridge = CampusBridge(manager, building, config)
    observer = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    subscribed = Event()
    inbox = Queue()
    observer.on_connect = lambda client, *args: client.subscribe("campus/#", qos=1)
    observer.on_subscribe = lambda *args: subscribed.set()
    observer.on_message = lambda client, userdata, msg: inbox.put((msg.topic, msg.payload))

    def receive():
        try:
            topic, payload = inbox.get(timeout=5)
        except Empty:
            raise RuntimeError("Missing MQTT message. Stop other simulators and check broker.")
        return topic, json.loads(payload)

    def send(action, value):
        prefix = "campus/1/505/ventilationfan/V505/"
        payload = command_message("V505", action, value, "check_mqtt", "Control test")
        observer.publish(prefix + "command", payload, qos=1).wait_for_publish(timeout=5)
        try:
            topic, data = manager.commands.get(timeout=5)
        except Empty:
            raise RuntimeError("V505 command not received")
        bridge.apply_command(topic, data)
        manager.commands.task_done()
        bridge.pending.pop().wait_for_publish(timeout=5)
        for _ in range(100):
            topic, result = receive()
            if topic == prefix + "state" and result["last_command"] == action:
                field = "mode" if action == "SET_MODE" else "value"
                require(result[field] == value, "Incorrect actuator state")
                print("PASS V505", action, value)
                return
        raise RuntimeError("Missing state response")

    try:
        observer.connect(host, port)
        observer.loop_start()
        require(subscribed.wait(5), "Observer subscription timeout")
        manager.connect()
        simulation_step(building, clock, "normal", 0, config)
        bridge.tick(clock, 0)
        expected = set(building.latest_values())
        readings, states = set(), set()
        for _ in range(100):
            topic, payload = receive()
            if topic.endswith("/telemetry"):
                require(payload["status"] == "OK" and payload["sequence"] == 1, "Invalid reading")
                readings.add(payload["device_id"])
            if topic.endswith("/state"):
                states.add(payload["device_id"])
            if readings | states == expected:
                break
        require(readings | states == expected, "Some devices did not publish")
        print(f"PASS {len(readings)} sensors + {len(states)} actuators")
        send("SET_MODE", "MANUAL")
        send("SET", True)
        send("SET_MODE", "AUTO")
        print("MQTT CHECK OK")
    finally:
        manager.disconnect()
        observer.disconnect()
        observer.loop_stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=1883)
    args = parser.parse_args()
    check(args.host, args.port)
