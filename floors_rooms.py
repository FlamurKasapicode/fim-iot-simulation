from classes import *
class Floors:
    def __init__(self,floor_number,number_of_rooms):
        self.floor_number = floor_number
        self.number_of_rooms = number_of_rooms
        self.rooms = []
    def add_room(self,room):
        self.rooms.append(room)
    def scan(self):
        for i in self.rooms:
            i.scan()


class Rooms:
    def __init__(self,emri,nr_i_salles,temperatura,occupancy):
        self.emri = emri
        self.nr_i_sallas = nr_i_salles
        self.temperatura = temperatura
        self.occupancy = occupancy
        self.sensors = []
        self.actuators = []
    def scan(self):
        self.scan_sensors()
        self.scan_actuators()


    def add_actuator(self,device):
        self.actuators.append(device)
        #funksioni append eshte default ne python, ajo e vendos nje objekt ne fund te listes
    def scan_actuators(self):
        for i in self.actuators:
            if i.is_working:
                match i.device_identifier:
                    case "window":
                        if i.current_status:
                            print(f"{i} is open")
                        else :
                            print(f"{i} is closed")
                    case "smartlight":
                        if i.current_status:
                            print(f"{i} is on")
                        else :
                            print(f"{i} is off")
                    case "sprinkler":
                        if i.current_status:
                            print(f"{i} is on")
                        else :
                            print(f"{i} is off")
                    case "ventilationfan":
                        if i.current_status:
                            print(f"{i} is on")
                         else :
                            print(f"{i} is off")
                    case "projector":
                        if i.current_status:
                            print(f"{i} is on")
                        else :
                            print(f"{i} is off")
                    case "heaters":
                        if i.current_status:
                            print(f"{i} is on")
                        else :
                            print(f"{i} is off")
            else:
                print(f"{i.emri} is not working")

            print (f" {i.emri} is reporting : {i.current_status}")
#ky kod kontrollon se qfar lloji te aktuatori eshte dhe e raporton statusin e tij





    def scan_sensors(self):
        for i in self.sensors:
            print (f" {i.emri} is reporting : {i.current_status}")
    def add_sensors(self,device):
        self.sensors.append(device)

