from classes import *

class Rooms:
    def __init__(self,emri,nr_i_salles,temperatura,occupancy):
        self.emri = emri
        self.nr_i_sallas = nr_i_salles
        self.temperatura = temperatura
        self.occupancy = occupancy
        self.devices = []
    def add_device(self,device):
        self.devices.append(device)
    def scan(self):
        for i in self.devices:
            print (f" {i.emri} is reporting : {i.current_status}")


temperature_change = "neutral"
salla505 = Rooms("salla 505",505,20,0, )
thermometer505 = Devices("thermometer 505",salla505,"thermometer",0)
salla505.add_device(thermometer505)