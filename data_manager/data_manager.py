"""
Data Manager application.

Responsibilities:
  1. Subscribe to every topic on the broker (greenhouse/#).
  2. Persist every sensor reading / actuator event into the local DB.
  3. Run threshold rules against incoming DHT data and raise
     INFO / WARNING / ALARM messages on TOPIC_ALERTS.
  4. On ALARM, automatically command the relay (irrigation/ventilation) ON;
     when conditions return to normal, command it back OFF.
"""
import json
import sys
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

sys.path.append("..")
from common.config import (
    MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE, DB_PATH,
    TOPIC_ALL, TOPIC_DHT, TOPIC_BUTTON, TOPIC_KNOB, TOPIC_RELAY_STATE,
    TOPIC_ALERTS, TOPIC_RELAY_CMD,
    LEVEL_INFO, LEVEL_WARNING, LEVEL_ALARM,
    TEMP_WARNING_HIGH, TEMP_ALARM_HIGH, TEMP_WARNING_LOW, TEMP_ALARM_LOW,
    HUMIDITY_WARNING_LOW, HUMIDITY_ALARM_LOW, HUMIDITY_WARNING_HIGH, HUMIDITY_ALARM_HIGH,
)
from db import database


class DataManager:
    def __init__(self):
        self.conn = database.get_connection(DB_PATH)
        database.init_db(self.conn)
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="data-manager")
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self._relay_auto_on = False  # tracks whether WE turned the relay on

    # ---------------------------------------------------------------- MQTT
    def _on_connect(self, client, userdata, flags, rc, properties=None):
        print(f"[DATA-MANAGER] connected to broker (rc={rc})")
        client.subscribe(TOPIC_ALL)

    def _on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
        except json.JSONDecodeError:
            print(f"[DATA-MANAGER] bad payload on {msg.topic}: {msg.payload}")
            return

        if msg.topic == TOPIC_DHT:
            self._handle_dht(data)
        elif msg.topic == TOPIC_BUTTON:
            self._handle_actuator("button-1", "pressed" if data.get("pressed") else "released", data)
        elif msg.topic == TOPIC_KNOB:
            self._handle_actuator("knob-1", "light_level_changed", data)
        elif msg.topic == TOPIC_RELAY_STATE:
            self._handle_actuator("relay-1", "state_changed", data)

    # ------------------------------------------------------------ handlers
    def _handle_dht(self, data):
        ts = data.get("ts", datetime.now(timezone.utc).isoformat())
        sensor = data.get("sensor", "dht")
        temp = data.get("temperature")
        hum = data.get("humidity")

        database.insert_sensor_reading(self.conn, ts, sensor, temp, hum)
        print(f"[DATA-MANAGER] stored reading {sensor} T={temp} H={hum}")

        self._evaluate_rules(ts, temp, hum)

    def _handle_actuator(self, device, event, data):
        ts = data.get("ts", datetime.now(timezone.utc).isoformat())
        value = data.get("light_level", data.get("state", data.get("pressed")))
        database.insert_actuator_event(self.conn, ts, device, event, value)
        print(f"[DATA-MANAGER] stored actuator event {device} {event}={value}")

    # --------------------------------------------------------- rule engine
    def _evaluate_rules(self, ts, temp, hum):
        level, message = None, None

        if temp is not None and temp >= TEMP_ALARM_HIGH:
            level, message = LEVEL_ALARM, f"Temperature critical: {temp}\u00b0C (>= {TEMP_ALARM_HIGH})"
        elif temp is not None and temp <= TEMP_ALARM_LOW:
            level, message = LEVEL_ALARM, f"Temperature critical: {temp}\u00b0C (<= {TEMP_ALARM_LOW})"
        elif hum is not None and hum <= HUMIDITY_ALARM_LOW:
            level, message = LEVEL_ALARM, f"Humidity critical: {hum}% (<= {HUMIDITY_ALARM_LOW})"
        elif hum is not None and hum >= HUMIDITY_ALARM_HIGH:
            level, message = LEVEL_ALARM, f"Humidity critical: {hum}% (>= {HUMIDITY_ALARM_HIGH})"
        elif temp is not None and temp >= TEMP_WARNING_HIGH:
            level, message = LEVEL_WARNING, f"Temperature high: {temp}\u00b0C"
        elif temp is not None and temp <= TEMP_WARNING_LOW:
            level, message = LEVEL_WARNING, f"Temperature low: {temp}\u00b0C"
        elif hum is not None and hum <= HUMIDITY_WARNING_LOW:
            level, message = LEVEL_WARNING, f"Humidity low: {hum}%"
        elif hum is not None and hum >= HUMIDITY_WARNING_HIGH:
            level, message = LEVEL_WARNING, f"Humidity high: {hum}%"
        else:
            level, message = LEVEL_INFO, f"Conditions normal: T={temp}\u00b0C H={hum}%"

        self._publish_alert(ts, level, "data-manager", message)

        # Auto-actuation: turn irrigation/ventilation relay ON during an ALARM,
        # back OFF once we're the ones who turned it on and things normalized.
        if level == LEVEL_ALARM and not self._relay_auto_on:
            self._send_relay_command("ON")
            self._relay_auto_on = True
        elif level in (LEVEL_INFO, LEVEL_WARNING) and self._relay_auto_on:
            self._send_relay_command("OFF")
            self._relay_auto_on = False

    def _send_relay_command(self, command):
        self.client.publish(TOPIC_RELAY_CMD, json.dumps({
            "ts": datetime.now(timezone.utc).isoformat(),
            "command": command,
            "reason": "auto-rule",
        }))
        print(f"[DATA-MANAGER] -> relay command {command}")

    def _publish_alert(self, ts, level, source, message):
        database.insert_alert(self.conn, ts, level, source, message)
        self.client.publish(TOPIC_ALERTS, json.dumps({
            "ts": ts, "level": level, "source": source, "message": message,
        }))
        print(f"[DATA-MANAGER] ALERT [{level}] {message}")

    # ------------------------------------------------------------------ run
    def run(self):
        self.client.connect(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
        self.client.loop_forever()


if __name__ == "__main__":
    DataManager().run()
