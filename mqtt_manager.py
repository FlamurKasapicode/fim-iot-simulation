import json
from collections import defaultdict
from queue import Queue, Full
from threading import Event

import paho.mqtt.client as mqtt

from mqtt_topics import (
    telemetry_topic,
    state_topic,
    alert_topic
)

from mqtt_messages import (
    telemetry_message,
    state_message,
    alert_message
)


class MQTTManager:

    def __init__(self, host="localhost", port=1883):

        self.host = host
        self.port = port

        self.connected = Event()
        self.generation = 0
        self.sequence = defaultdict(int)
        self.commands = Queue(maxsize=200)

        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2
        )

        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message
        self.client.on_subscribe = self.on_subscribe

        self.client.reconnect_delay_set(
            min_delay=1,
            max_delay=30
        )

    # Handle broker connection
    def on_connect(self, client, userdata, flags,
                   reason_code, properties):

        if reason_code.is_failure:
            print("MQTT connection failed:", reason_code)
            return

        print("MQTT connected successfully")

        client.subscribe(
            "campus/+/+/+/+/command",
            qos=1
        )

    def on_subscribe(self, client, userdata, mid, reason_codes, properties):
        if any(code.is_failure for code in reason_codes):
            print("MQTT command subscription failed")
            return
        self.generation += 1
        self.connected.set()

    # Handle broker disconnection
    def on_disconnect(self, client, userdata,
                      disconnect_flags, reason_code, properties):

        self.connected.clear()

        if reason_code.is_failure:
            print("MQTT connection lost. Reconnecting...")

    # Receive and queue actuator commands
    def on_message(self, client, userdata, message):

        try:
            if message.retain:
                return

            data = json.loads(
                message.payload.decode("utf-8")
            )

            required_fields = {
                "device_id",
                "command",
                "value",
                "source",
                "reason",
                "timestamp"
            }

            if not isinstance(data, dict):
                raise ValueError("Invalid message format")

            if not required_fields.issubset(data):
                raise ValueError("Missing command fields")

            parts = message.topic.split("/")

            if len(parts) != 6 or parts[4] != data["device_id"]:
                raise ValueError("Device ID mismatch")

            self.commands.put_nowait(
                (message.topic, data)
            )

            print("Command received:", data["device_id"])

        except (ValueError, UnicodeDecodeError) as error:
            print("Invalid MQTT message:", error)

        except Full:
            print("Command queue is full")

    # Start MQTT communication
    def connect(self):

        self.connected.clear()

        self.client.connect(
            self.host,
            self.port,
            keepalive=60
        )

        self.client.loop_start()

        if not self.connected.wait(timeout=5):
            self.disconnect()
            raise ConnectionError(
                "MQTT broker connection timeout"
            )

    # Publish a JSON message
    def publish(self, topic, payload, qos=1):

        if not self.connected.is_set():
            raise ConnectionError("MQTT is not connected")

        result = self.client.publish(
            topic,
            payload,
            qos=qos
        )

        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(
                f"MQTT publish failed: {result.rc}"
            )

        return result

    # Publish sensor measurements
    def publish_telemetry(self, floor, room, device_type,
                          device_id, value, unit, status="OK"):

        topic = telemetry_topic(
            floor, room, device_type, device_id
        )

        self.sequence[topic] += 1

        payload = telemetry_message(
            device_id,
            device_type,
            floor,
            room,
            value,
            unit,
            self.sequence[topic],
            status
        )

        return self.publish(topic, payload)

    # Publish actuator state
    def publish_state(self, floor, room, device_type,
                      device_id, value, mode, source, reason, **metadata):

        topic = state_topic(
            floor, room, device_type, device_id
        )

        payload = state_message(
            device_id,
            device_type,
            floor,
            room,
            value,
            mode,
            source,
            reason,
            **metadata
        )

        return self.publish(topic, payload)

    # Publish device alerts
    def publish_alert(self, floor, room, device_type,
                      device_id, severity, reason,
                      value, threshold, active=True):

        topic = alert_topic(
            floor, room, device_type, device_id
        )

        payload = alert_message(
            device_id,
            device_type,
            floor,
            room,
            severity,
            reason,
            value,
            threshold,
            active
        )

        return self.publish(topic, payload)

    # Stop MQTT communication
    def disconnect(self):

        self.client.disconnect()
        self.client.loop_stop()
        self.connected.clear()