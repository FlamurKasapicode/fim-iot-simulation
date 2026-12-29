# rregullat e automatizimit


def check_value(salla,device_identifier):
    # kthen vleren vetem nese sensori eshte ne rregull
    sensor = salla.get_sensor(device_identifier)
    if sensor is None or not sensor.is_working or not sensor.is_valid():
        return None
    for i in salla.warnings:
        if sensor.emri in i:
            return None
    return sensor.current_status


def check_warnings(salla,time,thresholds):
    salla.warnings = []
    for i in salla.sensors:
        if not i.is_valid():
            salla.warnings.append(f"{i.emri} has an invalid value")
        elif time - i.last_update > thresholds["stale_minutes"]:
            salla.warnings.append(f"{i.emri} has stopped updating")
        elif i.device_identifier == "equipmentsensor" and i.current_status > thresholds["equipment_max"]:
            salla.warnings.append(f"equipment is too hot ({round(i.current_status,1)} C)")
    for i in salla.actuators:
        if not i.is_working:
            salla.warnings.append(f"{i.emri} has a fault")


def turn(salla,device_identifier,on,reason,force=False):
    device = salla.get_actuator(device_identifier)
    if device is None or not device.is_working or device.current_status == on:
        return
    if device.mode == "MANUAL" and not force:
        return
    device.record("SET", "automation", reason)
    if on:
        device.turn_on()
        if getattr(salla, "on_change", None):
            salla.on_change(device, reason)
        print (f"AUTO: {device.emri} turned on because {reason}")
    else:
        device.turn_off()
        if getattr(salla, "on_change", None):
            salla.on_change(device, reason)
        print (f"AUTO: {device.emri} turned off because {reason}")


def apply_rules(salla,thresholds):
    # 1. ventilimi ne baze te CO2
    co2 = check_value(salla,"airsensor")
    if co2 is not None:
        if co2 > thresholds["co2_high"]:
            turn(salla,"ventilationfan",True,"co2 is high")
        elif co2 < thresholds["co2_low"]:
            turn(salla,"ventilationfan",False,"co2 is normal")

    # 2. dritat ne baze te njerezve dhe drites
    light = check_value(salla,"lightsensor")
    if salla.occupancy == 0:
        turn(salla,"smartlight",False,"the room is empty")
    elif light is not None:
        if light < thresholds["light_low"]:
            turn(salla,"smartlight",True,"it is dark")
        elif light > thresholds["light_high"]:
            turn(salla,"smartlight",False,"there is enough light")

    # 3. pajisjet fiken kur salla rrin e zbrazet
    if salla.empty_minutes >= thresholds["empty_minutes"]:
        turn(salla,"projector",False,"the room is empty")
        turn(salla,"equipmentswitch",False,"the room is empty")
    elif salla.occupancy > 0:
        turn(salla,"projector",True,"people are in the room")
        if not salla.overheated:
            turn(salla,"equipmentswitch",True,"people are in the room")

    for i in salla.warnings:
        if "too hot" in i:
            salla.overheated = True
            turn(salla,"equipmentswitch",False,"the equipment is too hot",force=True)

    # temperatura
    temperature = check_value(salla,"thermometer")
    if temperature is not None:
        if temperature > thresholds["temperature_high"]:
            turn(salla,"window",True,"it is too warm")
            turn(salla,"heaters",False,"it is too warm")
        elif temperature < thresholds["temperature_low"]:
            turn(salla,"window",False,"it is too cold")
            turn(salla,"heaters",True,"it is too cold")
        elif temperature > thresholds["temperature_low"] + 3:
            turn(salla,"heaters",False,"the temperature is ok")
        if temperature < thresholds["temperature_high"] - 2:
            turn(salla,"window",False,"the temperature is ok")
