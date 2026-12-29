# FIM campus simulator · Stage 2 MQTT integration

Based on Stage 1 by Flamur Kasapi and Ehad Shehu. MQTT integration for Erëza Hamiti's branch, base 9d9abd7. The original Stage 1 guide follows below and describes offline operation.

## Windows PowerShell

Run from the project root. For a new environment use Python 3.10+ and the following commands. Skip creation if .venv exists.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest -v
Get-Service mosquitto
```

Install Eclipse Mosquitto from https://mosquitto.org/download/ with the Windows service. Use one local broker. If the service exists but is stopped, run `Start-Service mosquitto` in an elevated PowerShell window. The default client configuration in config.json uses localhost:1883. For a standalone local demonstration without the service, run the following in a dedicated terminal only when the port is free.

```powershell
& "C:\Program Files\mosquitto\mosquitto.exe" -c .\mosquitto-local.conf -v
```

With the simulator stopped and a local test broker, run `python check_mqtt.py`. This creates a temporary in-memory simulation and exchanges real MQTT messages with an independent client. It verifies 15 sensors and 9 actuators and sends MANUAL, ON, AUTO commands to V505. Do not run it alongside a second simulator.

Terminal 1 monitors all topics.

```powershell
& "C:\Program Files\mosquitto\mosquitto_sub.exe" -h localhost -p 1883 -t "campus/#" -v
```

Terminal 2 runs one scenario at a time.

```powershell
python main.py
python main.py high_occupancy
python main.py sensor_failure --demo
python main.py equipment_fault --demo
python main.py --no-mqtt
```

A completed run overwrites results.csv. The demo uses 30 steps, 5 simulated minutes per step, one second between steps. C505 stops after six readings and triggers an alert after the configured stale interval. T201 sends one INVALID value of -999. P505 enters FAULT and ES201 shuts down on overtemperature in the equipment fault scenario. Restarting the simulator resets the model and sequence counters.

## MQTT contract for the dashboard

Use `campus/{floor}/{room}/{device_type}/{device_id}/{kind}`. IDs and device types come from config.json. The final level selects one of these UTF-8 JSON messages. The four constructors in mqtt_messages.py define the fields. All timestamps are UTC. QoS 1 may deliver duplicates. Commands must not be retained.

| Kind | Direction | Fields and handling |
| --- | --- | --- |
| telemetry | Simulator to dashboard | device_id, device_type, floor, room, value, unit, timestamp, sequence, status. Chart OK samples only. Detect gaps per device. |
| state | Simulator to dashboard | Same device identity, value, mode, source, reason, timestamp, status, last_command, changed_at. Use changed_at to distinguish an action from a periodic refresh. |
| command | Dashboard to simulator | device_id, command, value, source, reason, timestamp. Use command_message to generate the timestamp on send. |
| alert | Simulator to dashboard | Same device identity, severity, reason, value, threshold, timestamp, active. Match by topic and reason. Clear on active=false and expire stale entries after a simulator restart. |

Example for V505: publish SET_MODE with "MANUAL" to `campus/1/505/ventilationfan/V505/command`, wait for the state response, then SET with true or false. SET_MODE with "AUTO" restores automation on the next step. The simulator processes queued commands once per simulation step after rules. A fault blocks control. The Stage 1 overtemperature lockout takes priority over manual ON until restart. Invalid or expired commands (over 30 s clock difference) are logged and rejected. Confirm changes via state.

In config.json set mqtt.publish_every_steps to a positive integer. A value of 1 publishes on every step. State changes, fault transitions and recovery can publish sooner. The interval includes processing time. Set mqtt.enabled to false or use --no-mqtt for Stage 1. Use --config followed by another JSON path to change the building. The supplied tests expect the original 24 devices.

## Room totals and evaluation

Each floor and room publishes one additional JSON summary on `campus/{floor}/{room}/room/{room}/summary` per publication interval. Sum the latest summary per distinct (floor, room) for building occupancy and simulated watts. Do not also sum occupancy sensors. These are model values including rooms without dedicated occupancy sensors. Use the model name, capacity, occupied flag and sim_time for room selection. Exclude stale summaries from live totals and flag partial coverage.

The simulated_watts table assigns example loads in W per active, healthy device. Lights 40, fan 75, projector 250, equipment 500, heater 1500, window 0. Standby, moving-window consumption and sensor power are excluded. These illustrative assumptions are editable and are not physical measurements.

Run the tests, then stop other simulators, command sources and dashboards. Leave the broker running on 127.0.0.1:1883.

```powershell
python -m unittest -v
python evaluate.py
```

The script verifies received C505, T201, P505 and E201 alerts on two accelerated runs. Then it compares six rooms with 18, 24 and 40 devices. Use config.json for 24 and configs/devices_18.json or configs/devices_40.json for the alternatives. For example, run `python main.py --config configs/devices_40.json --demo` separately.

Each experiment has a unique folder under experiments. Keep summary.csv, comparison.html and the action, alert and message CSV files for the selected run. Run with --steps 60 for a longer sample. The --interval argument sets target seconds per cycle (default 1). Each normal run starts at 08:00 with five simulated minutes per step, fixed seed 42, one publication per step and a 30-step default. The three cases have different device mixes and action counts. Repeat runs to assess variability. First samples include startup effects. The observations are local and do not establish a universal capacity limit.

Timing uses perf_counter_ns on one host. MQTT latency starts just before the Paho publication call and ends at the separate subscriber callback. The summary uses telemetry only. Total message counts include states, room summaries and alerts. Match the first receipt by topic and exact payload. A message still missing two seconds after batch publication is counted as missing and excluded from latency statistics. Throughput includes pacing and is not the saturation rate.

Automation response starts immediately after the room sensor update and ends after each automatic actuator transition in that room. It includes warning checks, rule evaluation and earlier changes in the same step. This is software processing time, excluding sensor wait, MQTT round trip and dashboard refresh. P95 uses nearest rank. Each run writes new files and leaves the simulator results.csv unchanged.

---

# fim-iot-simulation
Projekti i IOT nga Flamur Kasapi dhe Ehad Shehu

## About
This is stage 1 of the project. It simulates the technical faculties building with 3 floors, 6 rooms and 24 devices.
The values of the sensors change depending on how many people are in the room and which devices are on.

## Requirements
Python 3.10 or newer (because we use match). No other libraries are needed.

## Installation
    python -m venv .venv
    .venv\Scripts\activate          (on linux/mac: source .venv/bin/activate)

## Running
    python main.py                      (normal teaching day)
    python main.py high_occupancy
    python main.py sensor_failure
    python main.py equipment_fault

Stop it with Ctrl+C.

When the simulation finishes, all values are saved to `results.csv` (not if you stop it early).

## Configuration
Everything is in config.json: rooms, capacity, devices, starting values and thresholds.
`real_seconds` and `sim_minutes` set the clock (now 1 second = 5 minutes), `steps` is how long it runs.

## Scenarios
- normal : rooms are at 60% capacity, with breaks at 10:00 and 12:00
- high_occupancy : rooms are full
- sensor_failure : the CO2 sensor in 505 stops at 08:30, the thermometer in 201 gives -999 at 08:50
- equipment_fault : the projector in 505 breaks at 08:30, the equipment in 201 starts overheating at 08:40

## Automation rules
- ventilation turns on when CO2 is high
- lights turn on when people are in the room and it is dark
- projector and equipment turn off when the room is empty for 15 minutes
- windows and heaters are used for the temperature

## Tests
    python -m unittest

## Demonstration
1. Show config.json and the classes
2. Run the tests
3. Run normal, then the other scenarios

## Streamlit dashboard

From the repository root with the virtual environment active and Mosquitto running, install the dependencies and run the dashboard in one terminal.

```powershell
python -m pip install -r requirements.txt
python -m unittest -v
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

Open the displayed local URL. Start `python main.py normal` in another activated terminal. The broker indicator and simulator freshness are separate. Open **Room & controls** and select **Floor 1 / Room 505**. On SL505 switch to MANUAL, wait for confirmation, choose OFF, then return to AUTO. Confirm the effect in the simulator. Use only one controller at a time. The UI shows confirmed states. A rejected or lost command leaves the displayed state unchanged.

Run `python main.py sensor_failure --demo` and `python main.py equipment_fault --demo` separately. Inspect Alerts & automation for C505, T201, P505 and E201. History is in memory, limited to 100 valid readings per sensor and 100 recent actions and alert transitions. A missing stream goes offline after four expected intervals (minimum five seconds). Stopping a demo also stops all streams. Start a new Streamlit process between independent experiments for a clean history.

The dashboard defaults to config.json. For a different device count set `$env:FIM_CONFIG="configs/devices_40.json"` before launching Streamlit and pass the same file to the simulator with --config. Remove the variable with `Remove-Item Env:FIM_CONFIG` to restore defaults.

### Reading the dashboard

- **Building overview** groups rooms by floor. Occupancy and simulated power totals include rooms with fresh summaries. Power is an estimate in watts.
- **Room & controls** shows confirmed device states above the charts. Select **Switch to MANUAL**, wait for MANUAL, try OFF and ON, then select **Switch to AUTO**. In AUTO the simulator decides whether the device stays on.
- **Sensor history** shows up to 100 valid readings per sensor. **Download room CSV** exports that room's buffered readings in chronological order, with UTC timestamps, floor, room, device ID, device type, value and unit. The file can include past readings after the simulator stops.
- **Alerts & automation** lists active alerts across the building. Room, severity and event filters apply only to the most recent 100 history entries.

### Interpreting alert history

A **Triggered** row records the first alert in an episode. Repeated updates refresh the active alert. A **Cleared** row records the end of that alert. Its value is shown as a dash because the MQTT clear message repeats the previous alarm value. Check the sensor chart for subsequent measurements. A timeout alone does not generate a Cleared event.

### Quick verification

Run `python -m unittest -v` from the repository root. For a live check, start both processes as described above. Confirm that Room 505 reports readings, export its CSV and check that every row belongs to floor 1 and room 505. In alert history, filter by Room 505 and WARNING. Compare Triggered and Cleared events, then reset all three filters. If no events appear, wait for a threshold crossing while the simulator runs.
