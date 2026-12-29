scenario_names = ["normal","high_occupancy","sensor_failure","equipment_fault"]


class SimulationClock:
    def __init__(self,start_hour,sim_minutes):
        self.minutes = start_hour * 60
        self.sim_minutes = sim_minutes
    def tick(self):
        self.minutes += self.sim_minutes
    def hour(self):
        return (self.minutes // 60) % 24
    def show(self):
        return f"{self.hour():02d}:{self.minutes % 60:02d}"


def occupancy_target(scenario,salla,minutes):
    hour = minutes / 60
    # pauzat dhe fundi i dites, sallat jan te zbrazta
    if hour < 8 or 10 <= hour < 10.5 or 12 <= hour < 13 or hour >= 16:
        return 0
    if scenario == "high_occupancy":
        return salla.capacity
    return int(salla.capacity * 0.6)


def apply_scenario(scenario,building,step):
    if scenario == "sensor_failure":
        if step == 6:
            # sensori i co2 ndalon se raportuari
            building.get_room(505).get_sensor("airsensor").is_working = False
        if step == 10:
            sensor = building.get_room(201).get_sensor("thermometer")
            sensor.current_status = -999
            sensor.is_working = False

    if scenario == "equipment_fault":
        if step == 6:
            projector = building.get_room(505).get_actuator("projector")
            projector.current_status = False
            projector.is_working = False
            projector.record("FAULT", "simulator", "Projector fault")
        if step >= 8:
            salla = building.get_room(201)
            if salla.is_on("equipmentswitch"):
                salla.equipment_temperature += 12
