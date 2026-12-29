"""One MQTT observer per dashboard process. All UI reads use a locked snapshot."""
import csv
from io import StringIO
import json
import math
import time
from collections import defaultdict, deque
from copy import deepcopy
from datetime import datetime, timezone
from threading import RLock

import paho.mqtt.client as mqtt
from floors import load_building
from mqtt_messages import command_message
from mqtt_topics import command_topic


class Monitor:
    def __init__(self, config):
        self.lock = RLock()
        self.settings = config["mqtt"]
        self.timeout = max(5, 4 * self.settings["publish_every_steps"] *
                           config["simulation"]["real_seconds"])
        self.started = time.monotonic()
        self.online = False
        self.rooms, self.devices, self.routes = {}, {}, {}
        building = load_building(config)
        self.room_types = {}
        for floor in config["floors"]:
            for room in floor["rooms"]:
                key = (floor["floor_number"], room["nr_i_salles"])
                label = room.get("room_type")
                self.room_types[key] = (label.strip() if isinstance(label, str) else "") or "Unspecified"
        for f in building.floors:
            for room in f.rooms:
                pair = f.floor_number, room.nr_i_salles
                self.rooms[pair] = (room.emri, room.capacity)
                self.routes[f"campus/{pair[0]}/{pair[1]}/room/{pair[1]}/summary"] = (pair, "summary")
                for d in room.sensors + room.actuators:
                    kind = "telemetry" if d in room.sensors else "state"
                    self.devices[d.id] = (*pair, d.device_identifier, kind)
                    for suffix in (kind, "alert"):
                        path = f"campus/{pair[0]}/{pair[1]}/{d.device_identifier}/{d.id}/{suffix}"
                        self.routes[path] = (d.id, suffix)
        self.latest, self.seen, self.errors, self.active = {}, {}, {}, {}
        self.history = defaultdict(lambda: deque(maxlen=100))
        self.actions = deque(maxlen=100)
        self.events = deque(maxlen=100)

    def start(self):
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self.connected
        self.client.on_disconnect = self.disconnected
        self.client.on_message = lambda c, u, msg: self.receive(msg.topic, msg.payload)
        self.client.connect_async(self.settings["host"], self.settings["port"])
        self.client.loop_start()
        return self

    def connected(self, client, userdata, flags, code, properties):
        self.online = not code.is_failure
        if self.online:
            client.subscribe("campus/#", qos=1)

    def disconnected(self, *args):
        self.online = False

    def send(self, key, action, value):
        if not self.online:
            raise ConnectionError("Broker offline")
        floor, room, kind, _ = self.devices[key]
        payload = command_message(key, action, value, "dashboard", "Operator request")
        info = self.client.publish(command_topic(floor,room,kind,key), payload, qos=1)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise ConnectionError("Publish failed")

    def receive(self, topic, payload):
        if topic not in self.routes:
            return
        key, kind = self.routes[topic]
        with self.lock:
            try:
                data = json.loads(payload)
                if not isinstance(data, dict):
                    raise ValueError()
                stamp = datetime.fromisoformat(data["timestamp"].replace("Z","+00:00"))
                if not stamp.tzinfo:
                    raise ValueError()
                pair = data["floor"], data["room"]
                if kind == "summary":
                    if (key != pair or type(data["occupancy"]) is not int or
                            not 0 <= data["occupancy"] <= self.rooms[key][1] or
                            not math.isfinite(data["power_w"]) or data["power_w"] < 0 or
                            not isinstance(data["sim_time"], str)):
                        raise ValueError()
                elif (data["device_id"] != key or
                      (*pair, data["device_type"]) != self.devices[key][:3]):
                    raise ValueError()
                if kind == "alert":
                    reason = data["reason"]
                    if (type(data["active"]) is not bool or not isinstance(reason,str)
                            or not {"severity","threshold","value"} <= data.keys()):
                        raise ValueError()
                    token = key, reason
                    if data["active"]:
                        if token not in self.active:
                            self.events.appendleft(data)
                        self.active[token] = (time.monotonic(), data)
                    elif self.active.pop(token, None):
                        self.events.appendleft(data)
                    self.errors.pop(topic,None)
                    return
                prev = self.latest.get(key,{})
                if kind == "telemetry":
                    seq = data["sequence"]
                    if (type(seq) is not int or seq < 1 or data["status"] not in ("INVALID","OK")
                            or not isinstance(data["unit"],str) or type(data["value"]) not in (int,float)
                            or not math.isfinite(data["value"])):
                        raise ValueError()
                    if prev.get("timestamp") == data["timestamp"]:
                        return
                    if seq <= prev.get("sequence",0):
                        self.history[key].clear()
                        for token in list(self.active):
                            if token[0] == key:
                                del self.active[token]
                    if data["status"] == "OK":
                        self.history[key].append((stamp, data["value"], data["unit"]))
                if kind == "state":
                    if (data["mode"] not in ("AUTO","MANUAL") or type(data["value"]) is not bool
                            or data["status"] not in ("FAULT","OK")
                            or not {"source","reason","last_command","changed_at"} <= data.keys()):
                        raise ValueError()
                    if data["changed_at"] and data["changed_at"] != prev.get("changed_at"):
                        self.actions.appendleft(data)
                self.latest[key] = data
                self.seen[key] = time.monotonic()
                self.errors.pop(topic,None)
            except (TypeError, ValueError, KeyError, AttributeError, OverflowError, RecursionError):
                self.errors[topic] = key

    def snapshot(self):
        with self.lock:
            now = time.monotonic()
            for token,(last,_) in list(self.active.items()):
                if now-last > self.timeout:
                    del self.active[token]
            status = {}
            for key in [*self.rooms,*self.devices]:
                if key in self.errors.values():
                    status[key] = "INVALID"
                elif now-self.seen.get(key,self.started) > self.timeout:
                    status[key] = "OFFLINE"
                else:
                    status[key] = self.latest.get(key,{}).get("status","OK" if key in self.latest else "WAIT")
            return (status, self.latest.copy(), deepcopy(self.history),
                    [v[1] for v in self.active.values()], list(self.actions),
                    list(self.events), list(self.errors))


def room_csv(pair, devices, history):
    """Export the selected room's chart samples, oldest first."""
    rows = []
    for key, (floor, room, kind, channel) in devices.items():
        if (floor, room) != pair or channel != "telemetry":
            continue
        for stamp, value, unit in history.get(key, ()):
            utc = stamp.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
            rows.append((utc, floor, room, key, kind, value, unit))

    def cell(value):
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        return value

    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["timestamp_utc", "floor", "room", "device_id", "device_type", "value", "unit"])
    for row in sorted(rows, key=lambda r: (r[0], r[3])):
        writer.writerow(map(cell, row))
    return output.getvalue().encode("utf-8-sig")


def filter_events(events, location=None, severity=None, active=None):
    """Filter history by transition, preserving newest-first order."""
    return [
        event for event in events
        if (location is None or (event["floor"], event["room"]) == location)
        and (severity is None or event["severity"] == severity)
        and (active is None or event["active"] is active)
    ]


def history_entry(event):
    """A clear message repeats the previous alarm value, not a recovery sample."""
    return {**event, "value": event["value"] if event["active"] else None}
