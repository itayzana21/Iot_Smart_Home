"""
Local database layer (SQLite) for the Smart Greenhouse project.

Three tables:
  sensor_readings   -> every DHT (temperature/humidity) sample
  actuator_events    -> every button / knob / relay state change
  alerts              -> every INFO / WARNING / ALARM raised by the Data Manager

Swapping this for a cloud DB (e.g. MongoDB Atlas / Postgres on RDS) only
requires re-implementing this module's functions with the same signatures -
no other component needs to change, since only data_manager.py and gui/gui_app.py
talk to the DB.
"""
import sqlite3
import os
import threading

_lock = threading.Lock()


def get_connection(db_path):
    os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn):
    with _lock:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                sensor TEXT NOT NULL,
                temperature REAL,
                humidity REAL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS actuator_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                device TEXT NOT NULL,
                event TEXT NOT NULL,
                value TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                level TEXT NOT NULL,
                source TEXT NOT NULL,
                message TEXT NOT NULL
            )
        """)
        conn.commit()


def insert_sensor_reading(conn, ts, sensor, temperature, humidity):
    with _lock:
        conn.execute(
            "INSERT INTO sensor_readings (ts, sensor, temperature, humidity) VALUES (?,?,?,?)",
            (ts, sensor, temperature, humidity),
        )
        conn.commit()


def insert_actuator_event(conn, ts, device, event, value):
    with _lock:
        conn.execute(
            "INSERT INTO actuator_events (ts, device, event, value) VALUES (?,?,?,?)",
            (ts, device, event, str(value)),
        )
        conn.commit()


def insert_alert(conn, ts, level, source, message):
    with _lock:
        conn.execute(
            "INSERT INTO alerts (ts, level, source, message) VALUES (?,?,?,?)",
            (ts, level, source, message),
        )
        conn.commit()


def fetch_latest_readings(conn, limit=50):
    with _lock:
        cur = conn.execute(
            "SELECT * FROM sensor_readings ORDER BY id DESC LIMIT ?", (limit,)
        )
        return cur.fetchall()


def fetch_latest_alerts(conn, limit=50):
    with _lock:
        cur = conn.execute(
            "SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,)
        )
        return cur.fetchall()
