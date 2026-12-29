"""Connect Stage 1 objects to MQTT. Only the simulation thread changes devices."""
from datetime import datetime, timezone
from queue import Empty
from time import monotonic

from mqtt_topics import command_topic
from room_summary import room_summary


class CampusBridge:
    def __init__(self, manager, building, config):
        self.manager = manager
        self.thresholds = config["thresholds"]
        self.settings = config["mqtt"]
        self.period = self.settings["publish_every_steps"]
        if type(self.period) is not int or self.period < 1:
            raise ValueError("publish_every_steps must be a positive integer")
        self.watts = config.get("simulated_watts", {})
        self.rooms = [(f.floor_number, r) for f in building.floors for r in f.rooms]
        self.devices = []
        self.targets = {}
        self.previous = {}
        self.alerts = {}
        self.invalid = set()
        self.pending = []
        for floor in building.floors:
            for room in floor.rooms:
                for dev in room.sensors + room.actuators:
                    key = (floor.floor_number, room.nr_i_salles, dev.device_identifier, dev.id)
                    self.devices.append((key, dev))
                    if dev in room.actuators:
                        self.targets[command_topic(*key)] = (key, dev)

    def state(self, key, dev, force=False):
        state = (dev.current_status, dev.mode, dev.source, dev.reason,
                 dev.is_working, dev.last_command, dev.changed_at)
        if force or self.previous.get(key) != state:
            result = self.manager.publish_state(
                *key, *state[:4], working=dev.is_working,
                last_command=dev.last_command, changed_at=dev.changed_at)
            self.pending.append(result)
            self.previous[key] = state

    def apply_command(self, topic, data):
        if topic not in self.targets:
            raise ValueError("Unknown actuator address")
        key, dev = self.targets[topic]
        if data.get("device_id") != dev.id or not dev.is_working:
            raise ValueError("Wrong ID or faulty actuator")
        for field in ("reason", "source", "timestamp"):
            if not isinstance(data.get(field), str) or not data[field].strip():
                raise ValueError("Invalid " + field)
        sent = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
        if sent.tzinfo is None or abs((datetime.now(timezone.utc)-sent).total_seconds()) > 30:
            raise ValueError("Expired command or missing time zone")
        if dev.last_manual is not None and sent < dev.last_manual:
            raise ValueError("Out-of-order command")
        if dev.last_manual == sent and dev.last_payload == data:
            return
        command, value = data.get("command"), data.get("value")
        if command == "SET_MODE" and value in ("MANUAL", "AUTO"):
            dev.mode = value
        elif command == "SET" and type(value) is bool and dev.mode == "MANUAL":
            if value and dev.device_identifier == "equipmentswitch" and dev.salla.overheated:
                raise ValueError("Overtemperature lockout")
            dev.turn_on() if value else dev.turn_off()
        else:
            raise ValueError("Use SET_MODE first, then SET with a boolean in MANUAL")
        dev.last_manual = sent
        dev.last_payload = data.copy()
        dev.record(command, data["source"], data["reason"])
        self.state(key, dev, force=True)

    def commands(self):
        for _ in range(200):
            try:
                topic, data = self.manager.commands.get_nowait()
            except Empty:
                return
            try:
                self.apply_command(topic, data)
            except (ValueError, TypeError, OverflowError) as error:
                print("Rejected command:", error)
            finally:
                self.manager.commands.task_done()

    def alarm(self, key, event, due):
        old = self.alerts.get(key)
        if old and (not event or event[1] != old[1]):
            self.pending.append(self.manager.publish_alert(*key, *old, active=False))
            del self.alerts[key]
        if event and (due or key not in self.alerts):
            self.pending.append(self.manager.publish_alert(*key, *event))
            self.alerts[key] = event

    def sensor(self, key, dev, minutes, due):
        value, limits = dev.current_status, self.thresholds
        age = minutes - dev.last_update
        event = None
        if not dev.is_valid():
            if key not in self.invalid or (due and dev.is_working):
                self.pending.append(self.manager.publish_telemetry(
                    *key, value, dev.unit, "INVALID"))
            self.invalid.add(key)
            limit = dev.min_value if isinstance(value, (float, int)) and value < dev.min_value else dev.max_value
            event = ("WARNING", "Invalid sensor value", value, limit)
        elif age > limits["stale_minutes"]:
            event = ("CRITICAL", "Sensor stopped updating (minutes)", age, limits["stale_minutes"])
        elif dev.is_working and age == 0:
            recovered = key in self.invalid or (key in self.alerts and self.alerts[key][1].startswith("Sensor stopped"))
            self.invalid.discard(key)
            if due or recovered:
                self.pending.append(self.manager.publish_telemetry(*key, value, dev.unit))
            if key[2] == "equipmentsensor" and value > limits["equipment_max"]:
                event = ("CRITICAL", "Equipment overheating", value, limits["equipment_max"])
            elif key[2] == "airsensor" and value > limits["co2_high"]:
                event = ("WARNING", "High CO2", value, limits["co2_high"])
        self.alarm(key, event, due)

    def tick(self, clock, step):
        due = step % self.period == 0 or self.manager.generation != getattr(self, "generation", None)
        self.generation = self.manager.generation
        self.commands()
        for key, dev in self.devices:
            if dev in dev.salla.sensors:
                self.sensor(key, dev, clock.minutes, due)
            else:
                self.state(key, dev, due)
                fault = None if dev.is_working else ("CRITICAL", "Actuator fault", None, None)
                self.alarm(key, fault, due)
        if due:
            for floor, room in self.rooms:
                topic, payload = room_summary(floor, room, clock, self.watts)
                self.pending.append(self.manager.publish(topic, payload))
        # Bound the wait for the entire batch, not for each device.
        deadline = monotonic() + 3
        pending, self.pending = self.pending, []
        for result in pending:
            result.wait_for_publish(timeout=max(0.001, deadline-monotonic()))
            if not result.is_published():
                raise TimeoutError("Missing MQTT acknowledgement")
