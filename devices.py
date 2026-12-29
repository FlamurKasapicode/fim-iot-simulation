import random as r


def dynamic_temperature (salla,outside_temperature):
    # temperatura ndryshon pak nga pak, jo krejt random si me pare
    change = (outside_temperature - salla.temperatura) * 0.02
    change += salla.occupancy * 0.012     # njerezit e nxejne sallen
    if salla.is_on("heaters"):
        change += 0.6
    if salla.is_on("window"):
        change -= 0.8
    if salla.is_on("ventilationfan"):
        change -= 0.1
    change += r.uniform(-0.2,0.2)
    salla.temperatura += change


class Devices:
    def __init__(self,id,emri,salla,device_identifier,current_status):
        self.id = id
        self.emri = emri
        self.salla = salla
        self.device_identifier = device_identifier
        self.current_status = current_status
        self.is_working = True
        self.last_update = 0


class Sensors(Devices):
    min_value = 0
    max_value = 100
    unit = ""

    def update(self,value,time):
        if not self.is_working:
            return
        self.current_status = value
        self.last_update = time

    def is_valid(self):
        try:
            value = float(self.current_status)
        except (ValueError,TypeError):
            return False
        return self.min_value <= value <= self.max_value

    def take_scan(self):
        if not self.is_valid():
            print (f"  {self.emri} is reporting : {self.current_status} (invalid)")
        else:
            print (f"  {self.emri} is reporting : {round(self.current_status,1)} {self.unit}")


class TemperatureSensors(Sensors):
    min_value = -20
    max_value = 60
    unit = "C"
class AirQualitySensors(Sensors):
    min_value = 300
    max_value = 5000
    unit = "ppm"
class EquipmentTemperatureSensors(Sensors):
    max_value = 150
    unit = "C"
class OccupancySensors (Sensors):
    max_value = 200
    unit = "people"
class LightSensors(Sensors):
    max_value = 2000
    unit = "lux"


class Actuators(Devices):
    mode = "AUTO"
    source = "simulator"
    reason = "Initial state"
    last_command = None
    last_manual = None
    last_payload = None
    changed_at = None

    def record(self, command, source, reason):
        from datetime import datetime, timezone
        self.last_command = command
        self.source = source
        self.reason = reason
        self.changed_at = datetime.now(timezone.utc).isoformat(timespec="microseconds")


    def turn_on(self):
        if self.is_working:
            self.current_status = True
    def turn_off(self):
        if self.is_working:
            self.current_status = False
    def report(self):
        if not self.is_working:
            print (f"  {self.emri} is not working")
            return
        match self.device_identifier:
            case "window":
                if self.current_status:
                    print (f"  {self.emri} is open")
                else :
                    print (f"  {self.emri} is closed")
            case _:
                if self.current_status:
                    print (f"  {self.emri} is on")
                else :
                    print (f"  {self.emri} is off")

class Windows(Actuators):
    pass
class SmartLight(Actuators):
    pass
class Sprinklers(Actuators):
    pass
class VentilationFan (Actuators):
    pass
class Projector(Actuators):
    pass
class Heaters(Actuators):
    pass
class EquipmentSwitch(Actuators):
    pass


sensor_types = {
    "thermometer": TemperatureSensors,
    "airsensor": AirQualitySensors,
    "equipmentsensor": EquipmentTemperatureSensors,
    "occupancysensor": OccupancySensors,
    "lightsensor": LightSensors
}

actuator_types = {
    "window": Windows,
    "smartlight": SmartLight,
    "sprinkler": Sprinklers,
    "ventilationfan": VentilationFan,
    "projector": Projector,
    "heaters": Heaters,
    "equipmentswitch": EquipmentSwitch
}

# ky koment esht shenuar nga Flamur Kasapi
