# Smart Greenhouse — IoT Monitoring & Control System

**Submitted by:** Itay David Zana — 322874306
**Lecturer:** Yuri

A simulated IoT system for a greenhouse: sensor and actuator emulators publish
to an MQTT broker, a Data Manager persists everything to a database and raises
INFO/WARNING/ALARM alerts, and a desktop GUI shows it all live.

Modeled on the same layered pattern as [SmartHome](https://github.com/yuryyu/SmartHome),
applied to a greenhouse domain (temperature/humidity control, irrigation, grow-lights).

## Architecture

```
 ┌───────────────┐    ┌───────────────┐    ┌───────────────┐    ┌───────────────┐
 │ DHT Emulator  │    │Button Emulator│    │ Knob Emulator │    │Relay Emulator │
 │ (producer)    │    │ (actuator/in) │    │ (actuator/in) │    │ (actuator)    │
 └───────┬───────┘    └───────┬───────┘    └───────┬───────┘    └───────┬───────┘
         │                    │                    │              ▲     │
         └────────────────────┴─────── MQTT ───────┴──────────────┘     │
                                     (Mosquitto Broker)                  │
                                          │            commands ─────────┘
                            ┌─────────────┴─────────────┐
                            │       Data Manager         │
                            │  rules engine + DB writer  │
                            └─────────────┬───────────────┘
                                          │
                     ┌────────────────────┼───────────────────┐
                     │                                          │
              ┌──────┴──────┐                           ┌───────┴───────┐
              │  SQLite DB  │                            │   GUI App     │
              │(local/cloud)│                            │ (Tkinter)     │
              └─────────────┘                            └───────────────┘
```

## Components

| Component | Type | File |
|---|---|---|
| DHT22 sensor | Data/message producer | `emulators/dht_emulator.py` |
| Manual button | Actuator (human input) | `emulators/button_emulator.py` |
| Light knob | Actuator (human input) | `emulators/knob_emulator.py` |
| Irrigation relay | Actuator (commanded) | `emulators/relay_emulator.py` |
| Data Manager | Collector / rules engine | `data_manager/data_manager.py` |
| Database layer | Local SQLite (cloud-swappable) | `db/database.py` |
| GUI | Live dashboard | `gui/gui_app.py` |

## Alert Rules

| Condition | Level |
|---|---|
| Temp ≥ 35°C or ≤ 8°C | ALARM (auto turns relay ON) |
| Humidity ≤ 20% or ≥ 95% | ALARM (auto turns relay ON) |
| Temp ≥ 30°C or ≤ 12°C | WARNING |
| Humidity ≤ 30% or ≥ 85% | WARNING |
| Otherwise | INFO |

## Setup

```bash
# 1. Install MQTT broker (Ubuntu/Debian)
sudo apt-get install mosquitto mosquitto-clients
sudo systemctl start mosquitto        # or: mosquitto -p 1883 -d

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. (GUI needs Tk) sudo apt-get install python3-tk
```

## Running

Open 6 terminals from the project root (or use `run_demo.sh`):

```bash
python3 -m data_manager.data_manager
python3 -m emulators.dht_emulator
python3 -m emulators.button_emulator
python3 -m emulators.knob_emulator
python3 -m emulators.relay_emulator
python3 -m gui.gui_app
```

Or simply:

```bash
chmod +x run_demo.sh
./run_demo.sh
```

## Project Structure

```
smart_greenhouse/
├── common/config.py        # shared MQTT topics & thresholds
├── emulators/               # 4 emulators (1 producer + 3 actuators)
├── data_manager/            # collector + rules engine
├── db/database.py           # SQLite persistence layer
├── gui/gui_app.py           # Tkinter dashboard
├── docs/                    # screenshots / diagrams
├── requirements.txt
└── run_demo.sh
```
