from classes import *

class Rooms:
    def __init__(self,emri,nr_i_salles,temperatura,occupancy):
        self.emri = emri
        self.nr_i_sallas = nr_i_salles
        self.temperatura = temperatura
        self.occupancy = occupancy
        self.sensors = []
        self.actuators = []
    def add_sensor(self,device):
        self.sensors.append(device)
    def scan_sensors(self):
        for i in self.sensors:
            print (f" {i.emri} is reporting : {i.current_status}")
    def scan_actuators(self):
        for i in self.actuators:
            print (f" {i.emri} is reporting : {i.current_status}")
    def add_actuator(self,device):
        self.actuators.append(device)

