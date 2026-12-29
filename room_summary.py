"""Virtual room data, independent of whether the room has an occupancy sensor."""
from mqtt_messages import get_timestamp, encode_message


def room_summary(floor, room, clock, watts):
    power = sum(watts.get(d.device_identifier, 0) for d in room.actuators
                if d.is_working and d.current_status)
    number = room.nr_i_salles
    return (f"campus/{floor}/{number}/room/{number}/summary", encode_message({
        "floor": floor, "room": number, "name": room.emri,
        "occupancy": room.occupancy, "capacity": room.capacity,
        "occupied": room.occupancy > 0, "power_w": power,
        "sim_time": clock.show(), "timestamp": get_timestamp()
    }))
