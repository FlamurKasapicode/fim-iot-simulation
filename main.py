# FIM IoT Simulation - Development
from classes import *
from floors_rooms import *
import time

temperature_change = "neutral"
salla505 = Rooms("salla 505",505,20,0, )
thermometer505 = TemperatureSensors("thermometer 505",salla505,"thermometer",0)
window505 = Windows("window505",salla505,"Window",False)
heater505 = Heaters("heater505",salla505,"Heater",False)
salla505.add_sensor(thermometer505)
salla505.add_actuator(window505)
salla505.add_actuator(heater505)

salla505.scan_sensors()
salla505.scan_actuators()





while True:
    salla505.scan_sensors()
    salla505.scan_actuators()

    dynamic_temperature(salla505, "neutral")
    time.sleep(1)
    if salla505.temperatura > 25:
        print("hapet dritarja")
        window505.turn_on()
        dynamic_temperature(salla505,"decrease")

    if salla505.temperatura < 15:
        print("ndizet nxemja")
        window505.turn_off()
        heater505.turn_on()
        dynamic_temperature(salla505,"increase")
    if salla505.temperatura <23:
        window505.turn_off()
    if salla505.temperatura > 20:
        heater505.turn_off()
