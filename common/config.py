"""
Shared configuration for the Smart Greenhouse IoT simulation.
Every emulator, the Data Manager and the GUI import topics/thresholds from here
so the whole system stays in sync.
"""

# ---- MQTT Broker ----
MQTT_HOST = "localhost"
MQTT_PORT = 1883
MQTT_KEEPALIVE = 60

# ---- Topics -----------------------------------------------------------
# greenhouse/<category>/<device>/<subject>
TOPIC_DHT = "greenhouse/sensor/dht"                 # producer: temperature+humidity
TOPIC_BUTTON = "greenhouse/actuator/button/state"    # producer: manual irrigation button
TOPIC_KNOB = "greenhouse/actuator/knob/light_level"  # producer: light dimmer knob
TOPIC_RELAY_CMD = "greenhouse/actuator/relay/cmd"    # data manager -> relay (ON/OFF command)
TOPIC_RELAY_STATE = "greenhouse/actuator/relay/state"  # relay -> broadcasts its real state
TOPIC_ALERTS = "greenhouse/alerts"                   # data manager -> GUI (INFO/WARNING/ALARM)

TOPIC_ALL = "greenhouse/#"

# ---- Alert levels ----
LEVEL_INFO = "INFO"
LEVEL_WARNING = "WARNING"
LEVEL_ALARM = "ALARM"

# ---- Threshold rules used by the Data Manager --------------------------
TEMP_WARNING_HIGH = 30.0   # deg C
TEMP_ALARM_HIGH = 35.0
TEMP_WARNING_LOW = 12.0
TEMP_ALARM_LOW = 8.0

HUMIDITY_WARNING_LOW = 30.0  # %
HUMIDITY_ALARM_LOW = 20.0
HUMIDITY_WARNING_HIGH = 85.0
HUMIDITY_ALARM_HIGH = 95.0

# ---- Local DB ----
DB_PATH = "db/greenhouse.db"
