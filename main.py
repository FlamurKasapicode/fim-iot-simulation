# FIM IoT Simulation
import csv
import argparse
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
        if getattr(salla, "on_sample", None):
            salla.on_sample()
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
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", nargs="?", choices=scenario_names, default="normal")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--demo", action="store_true", help="Run 30 steps in approximately 30 seconds")
    parser.add_argument("--no-mqtt", action="store_true")
    args = parser.parse_args()
    scenario = args.scenario

    try:
        config = load_config(args.config)
        building = load_building(config)
        settings = config["simulation"]
        if args.demo:
            settings.update(steps=30, real_seconds=1, start_hour=8, sim_minutes=5)
        clock = SimulationClock(settings["start_hour"],settings["sim_minutes"])
    except FileNotFoundError:
        print (f"{args.config} was not found")
        return
    except (ValueError,KeyError) as e:
        print (f"the configuration is not valid : {e}")
        return

    # koha fillestare per sensoret
    for salla in building.all_rooms():
        for i in salla.sensors:
            i.last_update = clock.minutes

    manager = bridge = None
    mqtt_config = config.get("mqtt", {})
    rows = []
    try:
        if mqtt_config.get("enabled") and not args.no_mqtt:
            from mqtt_bridge import CampusBridge
            from mqtt_manager import MQTTManager
            manager = MQTTManager(mqtt_config["host"], mqtt_config["port"])
            bridge = CampusBridge(manager, building, config)
            manager.connect()
        for step in range(settings["steps"]):
            print(f"\n===== {building.emri} | {clock.show()} | scenario: {scenario} =====")
            simulation_step(building, clock, scenario, step, config)
            if bridge and manager.connected.is_set():
                try:
                    bridge.tick(clock, step)
                except (OSError, RuntimeError) as error:
                    bridge.pending.clear()
                    print("MQTT:", error)
            building.scan()
            rows.extend(collect_rows(building, clock))
            clock.tick()
            time.sleep(settings["real_seconds"])
    except KeyboardInterrupt:
        print("Simulation interrupted")
        return
    except OSError as error:
        parser.exit(1, f"MQTT: {error}. Check Mosquitto or use --no-mqtt.\n")
    finally:
        if manager:
            manager.disconnect()
    save_results(rows)
    print("results saved to results.csv")


if __name__ == "__main__":
    main()
