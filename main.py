# FIM IoT Simulation - Development
from classes import *
from floors_rooms import *
import time

temperature_change = "neutral"


floor1 = Floors(1,3)
salla505 = Rooms("salla 505",505,20,0, )
thermometer505 = TemperatureSensors("thermometer 505",salla505,"thermometer",0)
window505 = Windows("window505",salla505,"Window",False)
heater505 = Heaters("heater505",salla505,"Heater",False)
salla505.add_sensors(thermometer505)
salla505.add_actuator(window505)
salla505.add_actuator(heater505)
salla505.scan_sensors()
salla505.scan_actuators()
salla504= Rooms("salla 4",504,20,0, )
window504 = Windows("window504",504,"Window",False)
heater504 = Heaters("heater504",504,"Heater",False)
salla504.add_sensors(salla505)
salla504.add_actuator(window504)
salla504.add_actuator(heater504)
floor1.add_room(salla505)
floor1.add_room(salla504)





# shum text per arsyen qe duhet krijohet secili objekt dhe vendoset ne dhomen e duhur




while True:
    floor1.scan()
    time.sleep(1)




    # salla505.scan_sensors()
    # salla505.scan_actuators()
    #
    # dynamic_temperature(salla505, "neutral")
    # time.sleep(1)
    # if salla505.temperatura > 25:
    #     print("hapet dritarja")
    #     window505.turn_on()
    #     dynamic_temperature(salla505,"decrease")
    #
    # if salla505.temperatura < 15:
    #     print("ndizet nxemja")
    #     window505.turn_off()
    #     heater505.turn_on()
    #     dynamic_temperature(salla505,"increase")
    # if salla505.temperatura <23:
    #     window505.turn_off()
    # if salla505.temperatura > 20:
    #     heater505.turn_off()
