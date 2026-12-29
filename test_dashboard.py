import unittest
from dashboard_data import Monitor
from main import load_config
from mqtt_messages import telemetry_message, state_message, alert_message


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.m = Monitor(load_config("config.json"))
        self.topic = "campus/1/505/thermometer/T505/telemetry"

    def sample(self, seq):
        self.m.receive(self.topic,telemetry_message("T505","thermometer",1,505,21,"C",seq))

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
