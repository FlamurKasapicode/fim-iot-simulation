import json
from datetime import datetime, timezone


# Generate the current UTC timestamp
def get_timestamp():
    return datetime.now(timezone.utc).isoformat(
        timespec="microseconds"
    ).replace("+00:00", "Z")


# Convert message data to JSON
def encode_message(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False)


# Create sensor telemetry message
def telemetry_message(device_id, device_type, floor, room,
                      value, unit, sequence, status="OK"):

    if type(sequence) is not int or sequence < 1:
        raise ValueError("Invalid sequence number")

    message = {
        "device_id": device_id,
        "device_type": device_type,
        "floor": floor,
        "room": room,
        "value": value,
        "unit": unit,
        "timestamp": get_timestamp(),
        "sequence": sequence,
        "status": status
    }

    return encode_message(message)


# Create actuator state message
def state_message(device_id, device_type, floor, room,
                  value, mode, source, reason,
                  working=True, last_command=None, changed_at=None):

    if mode not in ("AUTO", "MANUAL"):
        raise ValueError("Invalid control mode")

    message = {
        "device_id": device_id,
        "device_type": device_type,
        "floor": floor,
        "room": room,
        "value": value,
        "mode": mode,
        "status": "OK" if working else "FAULT",
        "last_command": last_command,
        "changed_at": changed_at,
        "source": source,
        "reason": reason,
        "timestamp": get_timestamp()
    }

    return encode_message(message)


# Create actuator command message
def command_message(device_id, command, value, source, reason):

    if command not in ("SET", "SET_MODE"):
        raise ValueError("Invalid command")

    if command == "SET" and type(value) is not bool:
        raise ValueError("SET requires a boolean value")

    if command == "SET_MODE" and value not in ("AUTO", "MANUAL"):
        raise ValueError("Invalid control mode")

    message = {
        "device_id": device_id,
        "command": command,
        "value": value,
        "source": source,
        "reason": reason,
        "timestamp": get_timestamp()
    }

    return encode_message(message)


# Create alert message
def alert_message(device_id, device_type, floor, room,
                  severity, reason, value, threshold,
                  active=True):

    message = {
        "device_id": device_id,
        "device_type": device_type,
        "floor": floor,
        "room": room,
        "severity": severity,
        "reason": reason,
        "value": value,
        "threshold": threshold,
        "active": active,
        "timestamp": get_timestamp()
    }

    return encode_message(message)
