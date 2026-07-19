"""
Light-level Knob emulator.
Type: ACTUATOR (human input device).

Simulates a rotary dimmer knob (0-100%) that a user turns to set the
grow-light brightness. Publishes a retained value every time it "changes".

Publishes JSON to TOPIC_KNOB:
    {"ts": "...", "device": "knob-1", "light_level": 62}
"""
import json
import random
import sys
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

sys.path.append("..")
from common.config import MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE, TOPIC_KNOB

DEVICE_ID = "knob-1"


class KnobEmulator:
    def __init__(self):
        self.level = 50
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"emulator-{DEVICE_ID}")
        self.client.on_connect = self._on_connect

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        print(f"[KNOB] connected to broker (rc={rc})")

    def run(self):
        self.client.connect(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
        self.client.loop_start()
        try:
            while True:
                time.sleep(random.uniform(6, 15))
                self.level = max(0, min(100, self.level + random.randint(-20, 20)))
                payload = {
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "device": DEVICE_ID,
                    "light_level": self.level,
                }
                self.client.publish(TOPIC_KNOB, json.dumps(payload), retain=True)
                print(f"[KNOB] published {payload}")
        except KeyboardInterrupt:
            pass
        finally:
            self.client.loop_stop()
            self.client.disconnect()


if __name__ == "__main__":
    KnobEmulator().run()
