"""
Relay emulator (controls the irrigation pump / ventilation fan).
Type: ACTUATOR (commanded device).

Unlike the button/knob (human-driven inputs), the relay is driven by
commands: either the Data Manager (automatic reaction to an ALARM) or the
manual Button. It subscribes to TOPIC_RELAY_CMD and TOPIC_BUTTON, and
publishes its real (simulated) ON/OFF state to TOPIC_RELAY_STATE so the
GUI can show it.
"""
import json
import sys
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

sys.path.append("..")
from common.config import (
    MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE,
    TOPIC_RELAY_CMD, TOPIC_RELAY_STATE, TOPIC_BUTTON,
)

DEVICE_ID = "relay-1"


class RelayEmulator:
    def __init__(self):
        self.state = False
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"emulator-{DEVICE_ID}")
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        print(f"[RELAY] connected to broker (rc={rc})")
        client.subscribe(TOPIC_RELAY_CMD)
        client.subscribe(TOPIC_BUTTON)

    def _on_message(self, client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode())
        except json.JSONDecodeError:
            return

        turn_on = None
        if msg.topic == TOPIC_RELAY_CMD:
            turn_on = data.get("command") == "ON"
        elif msg.topic == TOPIC_BUTTON and data.get("pressed"):
            turn_on = not self.state  # manual button toggles relay

        if turn_on is not None and turn_on != self.state:
            self.state = turn_on
            self._publish_state()

    def _publish_state(self):
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "device": DEVICE_ID,
            "state": "ON" if self.state else "OFF",
        }
        self.client.publish(TOPIC_RELAY_STATE, json.dumps(payload), retain=True)
        print(f"[RELAY] published {payload}")

    def run(self):
        self.client.connect(MQTT_HOST, MQTT_PORT, MQTT_KEEPALIVE)
        self._publish_state()
        try:
            self.client.loop_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    RelayEmulator().run()
