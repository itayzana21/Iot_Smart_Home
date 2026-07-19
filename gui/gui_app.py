"""
Main GUI application for the Smart Greenhouse project.

- Subscribes directly to the MQTT broker (live view, no polling delay).
- Shows current temperature / humidity with a live rolling chart.
- Shows current actuator states (Button / Knob / Relay).
- Shows a scrolling, color-coded INFO / WARNING / ALARM status log
  (also persisted by the Data Manager into the DB).
"""
import json
import sys
import threading
import tkinter as tk
from collections import deque
from tkinter import ttk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import paho.mqtt.client as mqtt

sys.path.append("..")
from common.config import (
    MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE,
    TOPIC_DHT, TOPIC_BUTTON, TOPIC_KNOB, TOPIC_RELAY_STATE, TOPIC_ALERTS,
    LEVEL_INFO, LEVEL_WARNING, LEVEL_ALARM,
)

HISTORY_LEN = 40
ALERT_COLORS = {LEVEL_INFO: "#2e7d32", LEVEL_WARNING: "#e65100", LEVEL_ALARM: "#c62828"}


class GreenhouseGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Smart Greenhouse - Control & Monitoring")
        self.geometry("1000x650")
        self.configure(bg="#f4f6f5")

        self.temp_history = deque(maxlen=HISTORY_LEN)
        self.hum_history = deque(maxlen=HISTORY_LEN)

        self._build_layout()
        self._start_mqtt()

    # ------------------------------------------------------------- layout
    def _build_layout(self):
        style = ttk.Style(self)
        style.configure("Card.TLabelframe", background="#ffffff")
        style.configure("Card.TLabelframe.Label", font=("Helvetica", 11, "bold"))

        top = ttk.Frame(self)
        top.pack(fill="both", expand=True, padx=12, pady=12)

        # --- left: live readings + chart
        left = ttk.Labelframe(top, text="Live Sensor Data (DHT22)", style="Card.TLabelframe")
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        readings = ttk.Frame(left)
        readings.pack(fill="x", padx=10, pady=10)

        self.temp_var = tk.StringVar(value="-- \u00b0C")
        self.hum_var = tk.StringVar(value="-- %")
        ttk.Label(readings, text="Temperature:", font=("Helvetica", 12)).grid(row=0, column=0, sticky="w")
        ttk.Label(readings, textvariable=self.temp_var, font=("Helvetica", 20, "bold")).grid(row=0, column=1, sticky="w", padx=10)
        ttk.Label(readings, text="Humidity:", font=("Helvetica", 12)).grid(row=1, column=0, sticky="w")
        ttk.Label(readings, textvariable=self.hum_var, font=("Helvetica", 20, "bold")).grid(row=1, column=1, sticky="w", padx=10)

        self.fig = Figure(figsize=(5, 3.2), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=left)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # --- right: actuators + alert log
        right = ttk.Frame(top)
        right.pack(side="left", fill="both", expand=True)

        actuators = ttk.Labelframe(right, text="Actuator States", style="Card.TLabelframe")
        actuators.pack(fill="x", pady=(0, 8))
        grid = ttk.Frame(actuators)
        grid.pack(fill="x", padx=10, pady=10)

        self.button_var = tk.StringVar(value="idle")
        self.knob_var = tk.StringVar(value="--")
        self.relay_var = tk.StringVar(value="OFF")

        ttk.Label(grid, text="Manual Button:").grid(row=0, column=0, sticky="w")
        ttk.Label(grid, textvariable=self.button_var, font=("Helvetica", 11, "bold")).grid(row=0, column=1, sticky="w", padx=10)
        ttk.Label(grid, text="Light Knob:").grid(row=1, column=0, sticky="w")
        ttk.Label(grid, textvariable=self.knob_var, font=("Helvetica", 11, "bold")).grid(row=1, column=1, sticky="w", padx=10)
        ttk.Label(grid, text="Irrigation Relay:").grid(row=2, column=0, sticky="w")
        self.relay_label = ttk.Label(grid, textvariable=self.relay_var, font=("Helvetica", 11, "bold"))
        self.relay_label.grid(row=2, column=1, sticky="w", padx=10)

        status = ttk.Labelframe(right, text="Info / Warning / Alarm Status", style="Card.TLabelframe")
        status.pack(fill="both", expand=True)
        self.status_list = tk.Listbox(status, font=("Consolas", 10), activestyle="none")
        self.status_list.pack(fill="both", expand=True, padx=10, pady=10)

    # --------------------------------------------------------------- MQTT
    def _start_mqtt(self):
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gui-app")
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        threading.Thread(target=self._mqtt_loop, daemon=True).start()

    def _mqtt_loop(self):
        self.client.connect(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
        self.client.loop_forever()

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        for topic in (TOPIC_DHT, TOPIC_BUTTON, TOPIC_KNOB, TOPIC_RELAY_STATE, TOPIC_ALERTS):
            client.subscribe(topic)

    def _on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
        except json.JSONDecodeError:
            return
        # marshal back onto the Tk main thread
        self.after(0, self._handle_message, msg.topic, data)

    def _handle_message(self, topic, data):
        if topic == TOPIC_DHT:
            self._update_readings(data)
        elif topic == TOPIC_BUTTON:
            self.button_var.set("PRESSED" if data.get("pressed") else "idle")
        elif topic == TOPIC_KNOB:
            self.knob_var.set(f"{data.get('light_level')} %")
        elif topic == TOPIC_RELAY_STATE:
            state = data.get("state", "OFF")
            self.relay_var.set(state)
            self.relay_label.configure(foreground="#c62828" if state == "ON" else "#2e7d32")
        elif topic == TOPIC_ALERTS:
            self._append_alert(data)

    def _update_readings(self, data):
        temp, hum = data.get("temperature"), data.get("humidity")
        self.temp_var.set(f"{temp} \u00b0C")
        self.hum_var.set(f"{hum} %")
        self.temp_history.append(temp)
        self.hum_history.append(hum)

        self.ax.clear()
        self.ax.plot(list(self.temp_history), label="Temp (\u00b0C)", color="#e65100")
        self.ax.plot(list(self.hum_history), label="Humidity (%)", color="#1565c0")
        self.ax.legend(loc="upper left", fontsize=8)
        self.ax.set_ylim(0, 100)
        self.fig.tight_layout()
        self.canvas.draw()

    def _append_alert(self, data):
        level = data.get("level", LEVEL_INFO)
        line = f"[{data.get('ts', '')[11:19]}] {level:7s} {data.get('message', '')}"
        self.status_list.insert(0, line)
        self.status_list.itemconfig(0, fg=ALERT_COLORS.get(level, "black"))
        if self.status_list.size() > 200:
            self.status_list.delete(200, tk.END)


if __name__ == "__main__":
    GreenhouseGUI().mainloop()
