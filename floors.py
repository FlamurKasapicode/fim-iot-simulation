import json
from rooms import *


class Floors:
    def __init__(self,floor_number):
        self.floor_number = floor_number
        self.rooms = []
    def add_room(self,room):
        self.rooms.append(room)
    def scan(self):
        print (f"--- Floor {self.floor_number} ---")
        for i in self.rooms:
            i.scan()


class CampusBuilding:
    def __init__(self,emri):
        self.emri = emri
        self.floors = []
    def add_floor(self,floor):
        self.floors.append(floor)
    def all_rooms(self):
        rooms = []
        for i in self.floors:
            for j in i.rooms:
                rooms.append(j)
        return rooms
    def get_room(self,nr_i_salles):
        for i in self.all_rooms():
            if i.nr_i_salles == nr_i_salles:
                return i
        return None
    def latest_values(self):
        values = {}
        for i in self.all_rooms():
            for j in i.sensors + i.actuators:
                values[j.id] = j.current_status
        return values
    def scan(self):
        for i in self.floors:
            i.scan()


def create_device(data,room):
    type = data["type"]
    name = f"{type} {room.nr_i_salles}"
    if type in sensor_types:
        device = sensor_types[type](data["id"],name,room,type,data["value"])
        room.add_sensors(device)
    elif type in actuator_types:
        device = actuator_types[type](data["id"],name,room,type,data["value"])
        room.add_actuator(device)
    else:
        raise ValueError(f"unknown device type: {type}")


def load_building(config):
    try:
        building = CampusBuilding(config["building"])
        for f in config["floors"]:
            floor = Floors(f["floor_number"])
            for s in f["rooms"]:
                room = Rooms(s["emri"],s["nr_i_salles"],s["capacity"],
                             float(s["temperatura"]),int(s["occupancy"]),float(s["co2"]))
                for d in s["devices"]:
                    create_device(d,room)
                floor.add_room(room)
            building.add_floor(floor)
    except KeyError as e:
        raise ValueError(f"config is missing the field {e}")
    return building


def load_config(file_name):
    with open(file_name) as file:
        return json.load(file)
