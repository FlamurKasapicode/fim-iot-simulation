# MQTT topic structure for campus monitoring

BASE_TOPIC = "campus"

TOPIC_TYPES = ("telemetry", "state", "command", "alert")


def create_topic(floor, room, device_type, device_id, topic_type):
    if topic_type not in TOPIC_TYPES:
        raise ValueError(f"Invalid topic type: {topic_type}")

    parts = [floor, room, device_type, device_id]

    for part in parts:
        if part is None or not str(part).strip():
            raise ValueError("Topic fields cannot be empty")

        if any(char in str(part) for char in "/+#\x00"):
            raise ValueError(f"Invalid topic field: {part}")

    return f"{BASE_TOPIC}/{floor}/{room}/{device_type}/{device_id}/{topic_type}"


def telemetry_topic(floor, room, device_type, device_id):
    return create_topic(floor, room, device_type, device_id, "telemetry")


def state_topic(floor, room, device_type, device_id):
    return create_topic(floor, room, device_type, device_id, "state")


def command_topic(floor, room, device_type, device_id):
    return create_topic(floor, room, device_type, device_id, "command")


def alert_topic(floor, room, device_type, device_id):
    return create_topic(floor, room, device_type, device_id, "alert")