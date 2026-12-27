import random as r
from devices import *


class Rooms:
    def __init__(self,emri,nr_i_salles,capacity,temperatura,occupancy,co2):
        self.emri = emri
        self.nr_i_salles = nr_i_salles
        self.capacity = capacity
        self.temperatura = temperatura
        self.occupancy = occupancy
        self.co2 = co2
        self.light = 0
        self.equipment_temperature = 25
        self.empty_minutes = 0
        self.overheated = False
        self.sensors = []
        self.actuators = []
        self.warnings = []

    def add_actuator(self,device):
        self.actuators.append(device)
        #funksioni append eshte default ne python, ajo e vendos nje objekt ne fund te listes
    def add_sensors(self,device):
        self.sensors.append(device)

    def get_sensor(self,device_identifier):
        for i in self.sensors:
            if i.device_identifier == device_identifier:
                return i
        return None

    def get_actuator(self,device_identifier):
        for i in self.actuators:
            if i.device_identifier == device_identifier:
                return i
        return None

    def is_on(self,device_identifier):
        device = self.get_actuator(device_identifier)
        if device is None:
            return False
        return device.is_working and device.current_status

    def update(self,target,minutes,time,hour,outside_temperature):
        # njerezit hyjne dhe dalin pak nga pak
        if self.occupancy < target:
            self.occupancy = min(target,self.occupancy + r.randint(3,8))
        elif self.occupancy > target:
            self.occupancy = max(target,self.occupancy - r.randint(3,8))

        if self.occupancy == 0:
            self.empty_minutes += minutes
        else:
            self.empty_minutes = 0

        dynamic_temperature(self,outside_temperature)

        self.co2 += self.occupancy * 8 - (self.co2 - 400) * 0.05
        if self.is_on("ventilationfan"):
            self.co2 -= 150
        if self.is_on("window"):
            self.co2 -= 100
        self.co2 = max(400,min(self.co2,5000))

        # drita e diellit ne baze te ores
        if hour < 9:
            self.light = 150
        elif hour < 16:
            self.light = 500
        else:
            self.light = 80
        if self.is_on("smartlight"):
            self.light += 400
        self.light += r.randint(-20,20)

        switch = self.get_actuator("equipmentswitch")
        if switch is None or switch.current_status:
            goal = 50
        else:
            goal = 25
        self.equipment_temperature += (goal - self.equipment_temperature) * 0.2 + r.uniform(-1,1)

        self.update_sensors(time)

    def update_sensors(self,time):
        # aktuatoret qe punojne e raportojne gjendjen ne te njejten kohe
        for i in self.actuators:
            if i.is_working:
                i.last_update = time
        for i in self.sensors:
            match i.device_identifier:
                case "thermometer":
                    i.update(self.temperatura,time)
                case "airsensor":
                    i.update(self.co2,time)
                case "occupancysensor":
                    i.update(self.occupancy,time)
                case "lightsensor":
                    i.update(self.light,time)
                case "equipmentsensor":
                    i.update(self.equipment_temperature,time)

    def scan(self):
        print (f" {self.emri} ({self.occupancy}/{self.capacity} people)")
        self.scan_sensors()
        self.scan_actuators()
        for i in self.warnings:
            print (f"  WARNING: {i}")

    def scan_sensors(self):
        for i in self.sensors:
            i.take_scan()

    def scan_actuators(self):
        for i in self.actuators:
            i.report()
#ky kod kontrollon se qfar lloji te aktuatori eshte dhe e raporton statusin e tij
