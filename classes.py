import random as r
import time
class Fakullteti:
    def __init__(self,emri,adressa,nr_i_sallave,nr_i_amfiteatrave,nr_i_korridorave):
        self.emri = emri
        self.adressa = adressa
        self.nr_i_sallave = nr_i_sallave
        self.nr_i_amfiteatrave = nr_i_amfiteatrave
        self.nr_i_korridorave = nr_i_korridorave
class sallat:
    def __init__(self,emri,nr_i_sallas,temperatura,occupancy):
        self.emri = emri
        self.nr_i_sallas = nr_i_sallas
        self.temperatura = temperatura
        self.occupancy = occupancy
class devices:
    def __init__(self,emri,salla,device_identifier,current_status):
        self.emri = emri
        self.salla = salla
        self.device_identifier = device_identifier
        self.current_status = current_status
    def scan(salla,device):
        if device == thermometer:
            print(f"temperatura e dhomes {salla.emri} eshte : {salla.temperatura}")


def dynamic_temperature (salla):
    if temperature_change == "increase":
        salla.temperatura += r.uniform(0,2)
    elif temperature_change == "decrease":
        salla.temperatura += r.uniform(-2,0)
    elif temperature_change == "neutral":
        salla.temperatura += r.uniform(-2,2)




temperature_change = "neutral"
salla1 = sallat("salla 505",505,20,0 )
thermometer = devices("thermometer",salla1,"thermometer",0)

while True:
    devices.scan(salla1,thermometer)
    dynamic_temperature(salla1)
    time.sleep(1)
    if salla1.temperatura > 25:
        print("hapet dritarja")
        temperature_change = "decrease"

    if salla1.temperatura < 15:
        print("ndizet nxemja")
        temperature_change = "increase"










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
