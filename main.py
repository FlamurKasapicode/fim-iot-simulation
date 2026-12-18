# FIM IoT Simulation - Development
from classes import *
from floors_rooms import *
import time

temperature_change = "neutral"
salla505 = Rooms("salla 505",505,20,0, )
thermometer505 = Devices("thermometer 505",salla505,"thermometer",0)
salla505.add_device(thermometer505)

salla505.scan()





while True:
    salla505.scan()
    dynamic_temperature(salla505, "neutral")
    time.sleep(1)
    if salla505.temperatura > 25:
        print("hapet dritarja")
        dynamic_temperature(salla505,"decrease")

    if salla505.temperatura < 15:
        print("ndizet nxemja")
        dynamic_temperature(salla505,"increase")

