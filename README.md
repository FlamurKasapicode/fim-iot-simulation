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
