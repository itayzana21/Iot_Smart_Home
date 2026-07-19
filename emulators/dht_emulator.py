"""
DHT22 Temperature/Humidity sensor emulator.
Type: DATA / MESSAGE PRODUCER.

Simulates a realistic slow drifting temperature+humidity signal (as a real
greenhouse would show over a day) with random noise, and occasionally injects
a heat-wave / dry spell so the Data Manager's WARNING/ALARM rules get triggered
during a demo.

Publishes JSON to TOPIC_DHT every PUBLISH_INTERVAL seconds:
    {"ts": "...", "sensor": "dht22-1", "temperature": 24.3, "humidity": 55.1}
"""
import json
import random
import sys
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

sys.path.append("..")
from common.config import MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE, TOPIC_DHT

SENSOR_ID = "dht22-1"
PUBLISH_INTERVAL = 3  # seconds


class DHTEmulator:
    def __init__(self):
        self.temperature = 24.0
        self.humidity = 55.0
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"emulator-{SENSOR_ID}")
        self.client.on_connect = self._on_connect

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        print(f"[DHT] connected to broker (rc={rc})")

    def _drift(self):
        # random walk + occasional spike to simulate heat waves / dry spells
        self.temperature += random.uniform(-0.6, 0.6)
        self.humidity += random.uniform(-1.5, 1.5)

        if random.random() < 0.03:  # ~3% chance of a spike event
            self.temperature += random.choice([-6, 6])
        if random.random() < 0.03:
            self.humidity += random.choice([-15, 15])

        self.temperature = max(0, min(45, self.temperature))
        self.humidity = max(0, min(100, self.humidity))

    def run(self):
        self.client.connect(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
        self.client.loop_start()
        try:
            while True:
                self._drift()
                payload = {
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "sensor": SENSOR_ID,
                    "temperature": round(self.temperature, 1),
                    "humidity": round(self.humidity, 1),
                }
                self.client.publish(TOPIC_DHT, json.dumps(payload))
                print(f"[DHT] published {payload}")
                time.sleep(PUBLISH_INTERVAL)
        except KeyboardInterrupt:
            pass
        finally:
            self.client.loop_stop()
            self.client.disconnect()


if __name__ == "__main__":
    DHTEmulator().run()
