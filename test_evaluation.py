import json
import unittest
from main import load_building, load_config, SimulationClock
from room_summary import room_summary
from evaluate import stats


class EvaluationTests(unittest.TestCase):
    def test_configurations(self):
        for n in (18,24,40):
            building = load_building(load_config("config.json" if n==24 else f"configs/devices_{n}.json"))
            self.assertEqual(len(building.latest_values()),n)
            self.assertEqual(len(building.all_rooms()),6)
            self.assertEqual(sum(len(r.sensors)+len(r.actuators) for r in building.all_rooms()), n)

    def test_summary(self):
        cfg = load_config("config.json")
        room = load_building(cfg).get_room(504)
        room.occupancy = 11
        fan = room.get_actuator("ventilationfan")
        fan.turn_on()
        def summary():
            return json.loads(room_summary(1, room, SimulationClock(8,5), cfg["simulated_watts"])[1])
        self.assertEqual(summary()["power_w"],75)
        self.assertEqual(summary()["occupancy"],11)
        fan.is_working = False
        self.assertEqual(summary()["power_w"],0)

    def test_mean_and_p95(self):
        self.assertEqual(stats(list(range(1,101))),[50.5,95])
        self.assertEqual(stats([]),["",""])
