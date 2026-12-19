import random as r
import time

class Fakullteti:
    def __init__(self,emri,adressa,nr_i_sallave,nr_i_amfiteatrave,nr_i_korridorave):
        self.emri = emri
        self.adressa = adressa
        self.nr_i_sallave = nr_i_sallave
        self.nr_i_amfiteatrave = nr_i_amfiteatrave
        self.nr_i_korridorave = nr_i_korridorave


def dynamic_temperature (salla,temperature_change):
    if temperature_change == "increase":
        salla.temperatura += r.uniform(0,2)
    elif temperature_change == "decrease":
        salla.temperatura += r.uniform(-2,0)
    elif temperature_change == "neutral":
        salla.temperatura += r.uniform(-2,2)
    for i in salla.sensors:
        if i.device_identifier == "thermometer":
            i.current_status = salla.temperatura



class Devices:
    def __init__(self,emri,salla,device_identifier,current_status):
        self.emri = emri
        self.salla = salla
        self.device_identifier = device_identifier
        self.current_status = current_status
        self.is_working = True


class Sensors(Devices):
    def take_scan(self):
        match self.device_identifier:
            case "thermometer":
                print (f"the temperature is {self.current_status}  ")
            case "AirSensor":
                print (f"the the air quality is is {self.current_status}  ")
            case "EquipmentSensor":
                print (f"the equipment is {self.current_status}  ")
            case "LightSensor":
                print (f"the light is {self.current_status}  ")
            case "occupancySensor":
                print (f"the occupancy is {self.current_status}  ")

class TemperatureSensors(Sensors):
    pass
class AirQualitySensors(Sensors):
    pass
class EquipmentTemperatureSensors(Sensors):
    pass
class OccupancySensors (Sensors):
    pass
class LightSensors(Sensors):
    pass



class Actuators(Devices):
    def turn_on(self):
        self.current_status = True
    def turn_off(self):
        self.current_status = False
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













# ky koment esht shenuar nga Flamur Kasapi
