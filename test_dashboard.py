import csv
from datetime import datetime
import unittest
from dashboard_data import Monitor, room_csv, filter_events, history_entry
from main import load_config
from mqtt_messages import telemetry_message, state_message, alert_message


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.m = Monitor(load_config("config.json"))
        self.topic = "campus/1/505/thermometer/T505/telemetry"

    def test_room_types_across_configurations(self):
        expected = {(1, 505): "Lecture Room", (1, 504): "Computer Lab",
                    (2, 201): "Mechatronics Lab", (2, 202): "Electronics Lab",
                    (3, 301): "Engineering Workshop", (3, 302): "Project Room"}
        for path in ("config.json", "configs/devices_18.json", "configs/devices_40.json"):
            with self.subTest(path=path):
                monitor = Monitor(load_config(path))
                self.assertEqual(monitor.room_types, expected)
                self.assertEqual(monitor.rooms[(1, 505)][1], 30)

    def test_optional_room_type(self):
        config = load_config("config.json")
        room = config["floors"][0]["rooms"][0]
        room.pop("room_type")
        self.assertEqual(Monitor(config).room_types[(1, 505)], "Unspecified")
        room["room_type"] = "  Seminar Room  "
        self.assertEqual(Monitor(config).room_types[(1, 505)], "Seminar Room")

    def sample(self, seq):
        self.m.receive(self.topic,telemetry_message("T505","thermometer",1,505,21,"C",seq))

    def test_csv_selected_room(self):
        stamp = datetime.fromisoformat("2026-12-29T10:00:00+01:00")
        history = {"T505": [(stamp, 21.5, "°C")], "T504": [(stamp, 18, "°C")]}
        raw = room_csv((1, 505), self.m.devices, history)
        rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["device_id"], "T505")
        self.assertEqual(rows[0]["timestamp_utc"], "2026-12-29T09:00:00.000000Z")
        self.assertEqual(rows[0]["value"], "21.5")
        self.assertEqual(rows[0]["unit"], "°C")

    def test_csv_empty(self):
        raw = room_csv((1, 505), self.m.devices, {})
        self.assertEqual(len(raw.decode("utf-8-sig").splitlines()), 1)

    def test_event_filters(self):
        event = dict(floor=1, room=505, severity="WARNING", active=False)
        events = [event, dict(event, active=True), dict(event, room=504),
                  dict(event, floor=2), dict(event, severity="CRITICAL")]
        self.assertEqual(filter_events(events, (1, 505), "WARNING", False), [event])
        self.assertEqual(filter_events(events, active=True), [events[1]])
        self.assertEqual(filter_events(events, severity="CRITICAL"), [events[-1]])

    def test_event_order_and_empty(self):
        event = dict(floor=1, room=505, severity="WARNING", active=True)
        events = [dict(event, active=False), event]
        self.assertEqual(filter_events(events), events)
        self.assertEqual(filter_events(events, (2, 201)), [])
        self.assertEqual(filter_events([]), [])

    def test_clear_does_not_display_old_co2_as_recovery(self):
        topic = "campus/1/505/airsensor/C505/alert"
        for active in (True, True, False):
            self.m.receive(topic, alert_message(
                "C505", "airsensor", 1, 505, "WARNING", "High CO2", 1015.9, 1000, active))
        snapshot = self.m.snapshot()
        self.assertEqual(snapshot[3], [])
        cleared, triggered = snapshot[5]
        self.assertIsNone(history_entry(cleared)["value"])
        self.assertEqual(history_entry(cleared)["threshold"], 1000)
        self.assertEqual(history_entry(triggered)["value"], 1015.9)
        self.assertEqual(cleared["value"], 1015.9)

    def test_timeout_is_not_a_clear_event(self):
        self.m.receive(self.topic.replace("telemetry", "alert"),
                       alert_message("T505", "thermometer", 1, 505, "WARNING", "test", 70, 60, True))
        key = ("T505", "test")
        last, event = self.m.active[key]
        self.m.active[key] = (last - self.m.timeout - 1, event)
        snapshot = self.m.snapshot()
        self.assertEqual(snapshot[3], [])
        self.assertEqual([e["active"] for e in snapshot[5]], [True])

    def test_csv_after_sensor_restart(self):
        self.sample(10)
        self.sample(1)
        history = self.m.snapshot()[2]
        raw = room_csv((1, 505), self.m.devices, history)
        rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["device_id"], "T505")

    def test_history_limit(self):
        for seq in range(1,111):
            self.sample(seq)
        self.assertEqual(len(self.m.history["T505"]),100)

    def test_invalid_recovery(self):
        self.m.receive(self.topic,b"broken")
        self.assertEqual(self.m.snapshot()[0]["T505"],"INVALID")
        self.sample(1)
        self.assertEqual(self.m.snapshot()[0]["T505"],"OK")

    def test_offline(self):
        self.sample(1)
        self.m.seen["T505"] -= self.m.timeout+1
        self.assertEqual(self.m.snapshot()[0]["T505"],"OFFLINE")

    def test_alarm(self):
        for active in [True,False]:
            self.m.receive(self.topic.replace("telemetry","alert"),
                alert_message("T505","thermometer",1,505,"WARNING","test",70,60,active))
            self.assertEqual(bool(self.m.snapshot()[3]),active)

    def test_action_refresh(self):
        for _ in range(3):
            self.m.receive("campus/1/505/ventilationfan/V505/state",
                state_message("V505","ventilationfan",1,505,True,"AUTO","automation",
                              "High CO2",changed_at="2026-12-29T10:00:00Z"))
        self.assertEqual(len(self.m.actions),1)
