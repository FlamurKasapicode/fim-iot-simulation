import random as r
import time

class Fakullteti:
    def __init__(self,emri,adressa,nr_i_sallave,nr_i_amfiteatrave,nr_i_korridorave):
        self.emri = emri
        self.adressa = adressa
        self.nr_i_sallave = nr_i_sallave
        self.nr_i_amfiteatrave = nr_i_amfiteatrave
        self.nr_i_korridorave = nr_i_korridorave


class Devices:
    def __init__(self,emri,salla,device_identifier,current_status):
        self.emri = emri
        self.salla = salla
        self.device_identifier = device_identifier
        self.current_status = current_status
    def take_scan(self):
        print(f"temperatura ne  {self.salla.emri} eshte {self.salla.temperatura}")
        self.current_status = self.salla.temperatura



def dynamic_temperature (salla,temperature_change):
    if temperature_change == "increase":
        salla.temperatura += r.uniform(0,2)
    elif temperature_change == "decrease":
        salla.temperatura += r.uniform(-2,0)
    elif temperature_change == "neutral":
        salla.temperatura += r.uniform(-2,2)
    for i in salla.devices:
        if i.device_identifier == "thermometer":
            i.current_status = salla.temperatura




# class sesors(devices):
#     def __init__(self,emri,salla,device_identifier,current_status):
#         self.emri = emri
#         self.salla = salla
#         self.device_identifier = device_identifier
#         self.current_status = current_status
#
#
# class actuators(devices):
#     def __init__(self,emri,salla,device_identifier,current_status):
#         self.emri = emri
#         self.salla = salla
#         self.device_identifier = device_identifier
#         self.current_status = current_status
# ky koment esht shenuar nga Flamur Kasapi
