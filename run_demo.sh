#!/usr/bin/env bash
# Launches the whole Smart Greenhouse system for a demo/recording.
# Requires: mosquitto broker already running on localhost:1883.
set -e
cd "$(dirname "$0")"

echo "Starting Data Manager..."
python3 -m data_manager.data_manager &
DM_PID=$!
sleep 1

echo "Starting emulators..."
python3 -m emulators.dht_emulator &
python3 -m emulators.button_emulator &
python3 -m emulators.knob_emulator &
python3 -m emulators.relay_emulator &

echo "Starting GUI..."
python3 -m gui.gui_app

# When the GUI window is closed, stop everything else
echo "GUI closed, shutting down background processes..."
kill $DM_PID 2>/dev/null
pkill -f "emulators\." 2>/dev/null
