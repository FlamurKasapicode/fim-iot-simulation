"""Local MQTT evaluation. Stop main.py and dashboard before running."""
import argparse
import csv
import json
import math
import random
import statistics
import threading
import time
from datetime import datetime
from pathlib import Path
from queue import Queue, Empty

import paho.mqtt.client as mqtt

from main import load_config, load_building, simulation_step, SimulationClock
from mqtt_bridge import CampusBridge
from mqtt_manager import MQTTManager

now = time.perf_counter_ns


def save(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def stats(samples):
    if not samples:
        return ["", ""]
    return [round(statistics.mean(samples), 6),
            round(sorted(samples)[math.ceil(len(samples)*.95)-1], 6)]


class Probe(MQTTManager):
    def __init__(self, host, port):
        super().__init__(host, port)
        self.sent = {}

    def publish(self, topic, payload, qos=1):
        self.sent[(topic, payload)] = now()
        return super().publish(topic, payload, qos)


def capture(probe, inbox):
    expected = probe.sent
    seen = {}
    deadline = time.monotonic() + 2
    while len(seen) < len(expected):
        try:
            key, received = inbox.get(timeout=max(0, deadline-time.monotonic()))
        except Empty:
            break
        if key in expected:
            seen.setdefault(key, received)
    probe.sent = {}
    return [(topic, json.loads(payload),
             (seen[key]-start)/1e6 if key in seen else None)
            for key, start in expected.items() for topic, payload in [key]]


def run_case(n, scenario, steps, probe, inbox, out, seed, interval):
    config = load_config("config.json" if n == 24 else f"configs/devices_{n}.json")
    config["mqtt"]["publish_every_steps"] = 1
    random.seed(seed)
    building = load_building(config)
    bridge = CampusBridge(probe, building, config)
    clock = SimulationClock(8, 5)
    if len(bridge.devices) != n or len(building.latest_values()) != n:
        raise ValueError("Device count or duplicate ID")
    changes, messages, alarms, latency, response = [], [], [], [], []
    sample = [0]

    def sampled():
        sample[0] = now()

    def changed(device, reason):
        end = now()
        duration = (end-sample[0])/1e6
        changes.append([step, clock.show(), device.id, device.current_status, reason, duration])
        response.append(duration)

    for room in building.all_rooms():
        room.on_sample = sampled
        room.on_change = changed

    probe.sequence.clear()
    missing = batches = received = 0
    start = time.monotonic()
    for step in range(steps):
        cycle = time.monotonic()
        simulation_step(building, clock, scenario, step, config)
        bridge.tick(clock, step)
        for topic, data, ms in capture(probe, inbox):
            batches += 1
            kind = topic.split("/")[-1]
            if ms is None:
                missing += 1
            else:
                received += 1
                if kind == "telemetry":
                    latency.append(ms)
                if kind == "alert":
                    alarms.append([step,clock.show(),data["device_id"],data["severity"],
                                   data["reason"],data["value"],data["threshold"],data["active"]])
            messages.append([step,clock.show(),topic,data["timestamp"],data.get("sequence",""),
                             data.get("status",""),ms])
        clock.tick()
        time.sleep(max(0,interval-(time.monotonic()-cycle)))
    elapsed = time.monotonic()-start
    prefix = f"{scenario}_{n}"
    save(out/f"{prefix}_mqtt.csv", ["step","sim_time","topic","utc","sequence","status","latency_ms"], messages)
    save(out/f"{prefix}_actions.csv", ["step","sim_time","id","value","reason","response_ms"], changes)
    save(out/f"{prefix}_alerts.csv", ["step","sim_time","id","severity","reason","value","threshold","active"], alarms)
    if scenario != "normal":
        active = {(r[2],r[4]) for r in alarms if r[-1]}
        required = ({("C505","Sensor stopped updating (minutes)"),("T201","Invalid sensor value")}
                    if scenario=="sensor_failure" else
                    {("P505","Actuator fault"),("E201","Equipment overheating")})
        if not required <= active:
            raise RuntimeError(f"Missing alerts: {required-active}")
        print("PASS",scenario,sorted(required))
    print(f"{n} devices: {received}/{batches} MQTT messages, {missing} missing")
    return [n,steps,batches,received,missing,len(latency),*stats(latency),len(response),
            *stats(response),round(elapsed,3),round(received/elapsed,2),seed,interval]


def chart(out, rows):
    html = """<!doctype html><meta charset="utf-8"><title>FIM | MQTT</title>
    <style>body{max-width:780px;margin:4% auto;padding:20px;font:17px system-ui;color:#17354c}
    section{display:grid;grid-template-columns:115px 1fr 125px;align-items:center;margin:14px 0}
    i{display:block;height:22px;border-radius:3px}h2{margin-top:44px;font-size:20px}</style>
    <small>FIM / STAGE 2 • MATJE LOKALE</small><h1>Performanca sipas numrit të pajisjeve</h1>
    <p>Vlerat janë mesatare në milisekonda. Secili grafik fillon në zero dhe ka shkallën e vet.</p>"""
    for index,title,color in [(6,"Vonesa MQTT për telemetrinë","#006f79"),(9,"Reagimi lokal i automatizimit","#4059aa")]:
        html += f"<h2>{title}</h2>"
        peak = max([row[index] or 0 for row in rows]) or 1
        for row in rows:
            val = row[index]
            label = f"{val:.6f} ms" if val != "" else "Pa mostra"
            html += f'<section>{row[0]} pajisje<div><i style="width:{100*(val or 0)/peak}%;background:{color}"></i></div>{label}</section>'
    html += "<p>Mesazhe të pamatura brenda afatit: "+str(sum(r[4] for r in rows))+"</p>"
    html += "<p>Reagimi matet nga përditësimi i sensorëve deri te ndryshimi i aktuatorit. Nuk përfshin komunikimin MQTT. Shih summary.csv për P95 dhe numrin e mostrave.</p>"
    (out/"comparison.html").write_text(html, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--steps", type=int, default=30)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()
    if args.steps < 2 or args.interval < 0:
        parser.error("Use >=2 steps and a non-negative interval")
    out = Path("experiments")/datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out.mkdir(parents=True)
    probe = Probe("127.0.0.1", args.port)
    inbox = Queue()
    ready = threading.Event()
    observer = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    def observe(client, userdata, msg):
        timestamp = now()
        inbox.put(((msg.topic, msg.payload.decode("utf-8",errors="replace")),timestamp))

    observer.on_message = observe
    observer.on_connect = lambda client,*a: client.subscribe("campus/#", qos=1)
    observer.on_subscribe = lambda *a: ready.set()
    try:
        observer.connect("127.0.0.1",args.port)
        observer.loop_start()
        if not ready.wait(5):
            raise TimeoutError("Subscriber unavailable")
        probe.connect()
        for scenario in ("sensor_failure","equipment_fault"):
            run_case(24, scenario, 24, probe, inbox, out, 42, .1)
        rows = [run_case(n,"normal",args.steps,probe,inbox,out,42,args.interval)
                for n in (18,24,40)]
        save(out/"summary.csv",["devices","steps","sent","received","missing","telemetry_n",
            "mqtt_mean_ms","mqtt_p95_ms","actions_n","automation_mean_ms","automation_p95_ms",
            "elapsed_s","messages_per_s","seed","target_interval_s"],rows)
        chart(out,rows)
        print("Results:",out.resolve())
        if any(r[4] or not r[5] or not r[8] for r in rows):
            raise RuntimeError("Incomplete measurements. Check summary.csv")
        print("EVALUATION OK")
    finally:
        probe.disconnect()
        observer.disconnect()
        observer.loop_stop()


if __name__ == "__main__":
    main()
