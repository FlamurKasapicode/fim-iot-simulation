import unittest
from floors import *
from rules import *
from scenarios import *


class TestSimulation(unittest.TestCase):
    def setUp(self):
        self.config = load_config("config.json")
        self.building = load_building(self.config)
        self.thresholds = self.config["thresholds"]
        self.salla = self.building.get_room(505)

    def test_building(self):
        self.assertEqual(len(self.building.floors),3)
        self.assertEqual(len(self.building.all_rooms()),6)
        self.assertEqual(len(self.building.latest_values()),24)

    def test_unknown_device(self):
        with self.assertRaises(ValueError):
            create_device({"type":"radio","id":"R1","value":0},self.salla)

    def test_missing_field(self):
        with self.assertRaises(ValueError):
            load_building({"building":"FIM"})

    def test_invalid_value(self):
        sensor = self.salla.get_sensor("thermometer")
        sensor.current_status = "abc"
        self.assertFalse(sensor.is_valid())

    def test_stopped_sensor(self):
        check_warnings(self.salla,60,self.thresholds)
        self.assertIn("airsensor 505 has stopped updating",self.salla.warnings)

    def test_ventilation(self):
        self.salla.get_sensor("airsensor").current_status = 1500
        apply_rules(self.salla,self.thresholds)
        self.assertTrue(self.salla.is_on("ventilationfan"))

    def test_lights(self):
        self.salla.occupancy = 10
        apply_rules(self.salla,self.thresholds)
        self.assertTrue(self.salla.is_on("smartlight"))

    def test_empty_room(self):
        self.salla.get_actuator("projector").turn_on()
        self.salla.empty_minutes = 20
        apply_rules(self.salla,self.thresholds)
        self.assertFalse(self.salla.is_on("projector"))

    def test_clock(self):
        clock = SimulationClock(8,5)
        clock.tick()
        self.assertEqual(clock.show(),"08:05")


if __name__ == "__main__":
    unittest.main()
