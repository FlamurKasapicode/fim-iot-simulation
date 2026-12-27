# FIM IoT Simulation - Development
import csv
import sys
import time
from floors import *
from rules import *
from scenarios import *


def simulation_step(building,clock,scenario,step,config):
    thresholds = config["thresholds"]
    apply_scenario(scenario,building,step)
    for salla in building.all_rooms():
        target = occupancy_target(scenario,salla,clock.minutes)
        salla.update(target,clock.sim_minutes,clock.minutes,clock.hour(),
                     config["simulation"]["outside_temperature"])
        check_warnings(salla,clock.minutes,thresholds)
        apply_rules(salla,thresholds)


def save_results(rows):
    try:
        with open("results.csv","w",newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["time","room","device","value","warnings"])
            writer.writerows(rows)
    except PermissionError:
        print ("results.csv is open in another program, it was not saved")


def collect_rows(building,clock):
    rows = []
    values = building.latest_values()
    for salla in building.all_rooms():
        for i in salla.sensors + salla.actuators:
            value = values[i.id]
            if isinstance(value,float):
                value = round(value,1)
            rows.append([clock.show(),salla.emri,i.id,value," | ".join(salla.warnings)])
    return rows


def main():
    scenario = "normal"
    if len(sys.argv) > 1:
        scenario = sys.argv[1]
    if scenario not in scenario_names:
        print (f"unknown scenario {scenario}, use one of these: {scenario_names}")
        return

    try:
        config = load_config("config.json")
        building = load_building(config)
        settings = config["simulation"]
        clock = SimulationClock(settings["start_hour"],settings["sim_minutes"])
    except FileNotFoundError:
        print ("config.json was not found")
        return
    except (ValueError,KeyError) as e:
        print (f"the configuration is not valid : {e}")
        return

    # koha fillestare per sensoret
    for salla in building.all_rooms():
        for i in salla.sensors:
            i.last_update = clock.minutes

    rows = []
    for step in range(settings["steps"]):
        print ()
        print (f"===== {building.emri} | {clock.show()} | scenario: {scenario} =====")
        simulation_step(building,clock,scenario,step,config)
        building.scan()
        rows += collect_rows(building,clock)
        clock.tick()
        time.sleep(settings["real_seconds"])
    save_results(rows)
    print ("results saved to results.csv")


if __name__ == "__main__":
    main()
