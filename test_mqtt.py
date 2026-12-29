import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import Mock

from main import load_config, load_building, simulation_step, SimulationClock
from mqtt_bridge import CampusBridge
from mqtt_messages import command_message
from mqtt_topics import command_topic
from rules import apply_rules


class BridgeTests(unittest.TestCase):
    def setUp(self):
        output = redirect_stdout(StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)
        self.cfg = load_config("config.json")
        self.building = load_building(self.cfg)
        self.clock = SimulationClock(8, 5)
        self.room = self.building.get_room(505)
        self.manager = Mock(generation=1)
        from queue import Queue
        self.manager.commands = Queue()
        self.bridge = CampusBridge(self.manager, self.building, self.cfg)

    def run_step(self, step, scenario="normal"):
        simulation_step(self.building, self.clock, scenario, step, self.cfg)
        self.bridge.tick(self.clock, step)
        self.clock.tick()

    def command(self, action, value, device="V505"):
        msg = json.loads(command_message(device, action, value, "dashboard", "test"))
        topic = next(t for t in self.bridge.targets if t.endswith("/"+device+"/command"))
        self.bridge.apply_command(topic, msg)

    def test_all_devices(self):
        self.run_step(0)
        self.assertEqual(self.manager.publish_telemetry.call_count, 15)
        self.assertEqual(self.manager.publish_state.call_count, 9)

    def test_failure_and_invalid(self):
        for n in range(15):
            self.run_step(n, "sensor_failure")
        calls = [c.args for c in self.manager.publish_telemetry.call_args_list]
        self.assertEqual(sum(a[3]=="C505" for a in calls), 6)
        self.assertEqual([a[4] for a in calls if a[3]=="T201" and a[-1]=="INVALID"], [-999])
        self.assertTrue(any(c.args[3]=="C505" and c.args[4]=="CRITICAL"
                            for c in self.manager.publish_alert.call_args_list))

    def test_manual_and_auto(self):
        self.command("SET_MODE", "MANUAL")
        self.command("SET", True)
        self.run_step(0)
        self.assertTrue(self.room.is_on("ventilationfan"))
        self.command("SET_MODE", "AUTO")
        self.room.get_sensor("airsensor").current_status = 410
        apply_rules(self.room, self.cfg["thresholds"])
        self.assertFalse(self.room.is_on("ventilationfan"))

    def test_same_timestamp_distinct_commands(self):
        data = json.loads(command_message("V505", "SET_MODE", "MANUAL", "test", "test"))
        topic = command_topic(1,505,"ventilationfan","V505")
        self.bridge.apply_command(topic, data)
        data.update(command="SET", value=True)
        self.bridge.apply_command(topic, data)
        self.bridge.apply_command(topic, data)
        self.assertTrue(self.room.is_on("ventilationfan"))
        self.assertEqual(self.manager.publish_state.call_count, 2)

    def test_bad_commands(self):
        with self.assertRaises(ValueError):
            self.command("SET", True)
        data = json.loads(command_message("V505","SET_MODE","MANUAL","test","test"))
        with self.assertRaises(ValueError):
            self.bridge.apply_command(command_topic(2,505,"ventilationfan","V505"), data)
        data["timestamp"] = "2020-01-01T00:00:00Z"
        with self.assertRaises(ValueError):
            self.bridge.apply_command(command_topic(1,505,"ventilationfan","V505"), data)

    def test_manual_overheat_lockout(self):
        self.command("SET_MODE", "MANUAL", "ES201")
        self.command("SET", True, "ES201")
        for n in range(24):
            self.run_step(n, "equipment_fault")
        lab = self.building.get_room(201)
        self.assertTrue(lab.overheated)
        self.assertFalse(lab.is_on("equipmentswitch"))
        with self.assertRaises(ValueError):
            self.command("SET", True, "ES201")
        with self.assertRaises(ValueError):
            self.command("SET_MODE", "MANUAL", "P505")

    def test_interval(self):
        self.bridge.period = 3
        for n in range(5):
            self.run_step(n)
        self.assertEqual(self.manager.publish_telemetry.call_count, 30)

    def test_alarm_clears(self):
        sensor = self.room.get_sensor("airsensor")
        key = (1,505,"airsensor","C505")
        sensor.update(1300, 480)
        self.bridge.sensor(key,sensor,480,True)
        sensor.update(500,485)
        self.bridge.sensor(key,sensor,485,True)
        self.assertFalse(self.manager.publish_alert.call_args.kwargs["active"])

    def test_reconnect_refresh(self):
        self.bridge.period = 5
        self.run_step(0)
        self.manager.generation += 1
        self.run_step(1)
        self.assertEqual(self.manager.publish_telemetry.call_count, 30)
