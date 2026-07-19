"""
Manual irrigation Button emulator.
Type: ACTUATOR (human input device).

Simulates a physical push-button used to manually trigger the irrigation
pump (relay). In a real deployment this would be a GPIO-connected button;
here it randomly gets "pressed" every so often, and publishes a retained
state message so the GUI / Data Manager always know its last state.

Publishes JSON to TOPIC_BUTTON:
    {"ts": "...", "device": "button-1", "pressed": true}
"""
import json
import random
import sys
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

sys.path.append("..")
from common.config import MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE, TOPIC_BUTTON

DEVICE_ID = "button-1"


class ButtonEmulator:
    def __init__(self):
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"emulator-{DEVICE_ID}")
        self.client.on_connect = self._on_connect

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        print(f"[BUTTON] connected to broker (rc={rc})")

    def _publish(self, pressed):
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "device": DEVICE_ID,
            "pressed": pressed,
        }
        self.client.publish(TOPIC_BUTTON, json.dumps(payload), retain=True)
        print(f"[BUTTON] published {payload}")

    def run(self):
        self.client.connect(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
        self.client.loop_start()
        self._publish(False)
        try:
            while True:
                time.sleep(random.uniform(8, 20))
                self._publish(True)     # press
                time.sleep(1.5)
                self._publish(False)    # release
        except KeyboardInterrupt:
            pass
        finally:
            self.client.loop_stop()
            self.client.disconnect()


if __name__ == "__main__":
    ButtonEmulator().run()
