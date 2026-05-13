"""
Giả lập ESP32 firmware — publish data MQTT mỗi 30 giây.
Dùng để test backend + frontend khi chưa có phần cứng thực.

Chạy: python esp32_simulator.py
Hoặc: python esp32_simulator.py --interval 5 --drift   (5s, drift thời tiết xấu dần)
"""

import argparse
import json
import math
import random
import time
import paho.mqtt.client as mqtt

# ── Cấu hình MQTT ──────────────────────────────────────────────────
MQTT_HOST = "localhost"
MQTT_PORT = 1883
MQTT_USER = ""
MQTT_PASS = ""
STATION_ID = "station01"

TOPIC_DATA   = f"weather/{STATION_ID}/data"
TOPIC_STATUS = f"weather/{STATION_ID}/status"

# ── Giá trị nền ban đầu ────────────────────────────────────────────
BASE = {
    "temp":  28.5,
    "humid": 72.0,
    "noise": 50.0,
    "lux":   8000.0,
    "press": 1013.0,
    "co2":   420.0,
    "pm25":  20.0,
    "pm10":  35.0,
}

# Biên độ dao động ngẫu nhiên mỗi chu kỳ
NOISE = {
    "temp":  0.3,
    "humid": 1.5,
    "noise": 3.0,
    "lux":   500.0,
    "press": 0.5,
    "co2":   15.0,
    "pm25":  5.0,
    "pm10":  8.0,
}

# ── Trạng thái hiện tại (drift theo thời gian) ─────────────────────
current = dict(BASE)
tick = 0


def next_reading(drift: bool, interval: int) -> dict:
    global current, tick
    tick += 1

    # Drift: mô phỏng thời tiết xấu dần (áp suất giảm, bụi tăng)
    if drift:
        current["press"] = max(990.0, current["press"] - 0.05)
        current["pm25"]  = min(200.0, current["pm25"]  + 0.3)
        current["pm10"]  = min(300.0, current["pm10"]  + 0.5)
        current["co2"]   = min(2500.0, current["co2"]  + 1.0)

    # Chu kỳ ngày đêm 24h — dùng interval thực tế thay vì hardcode 30s
    hour_frac = (tick * interval / 3600) % 24
    sun = max(0, math.sin((hour_frac - 6) / 12 * math.pi))
    current["lux"]  = max(0.0, BASE["lux"] * sun + random.uniform(-200, 200))
    current["temp"] = BASE["temp"] + 4 * sun + random.uniform(-NOISE["temp"], NOISE["temp"])

    reading = {}
    for field, base_val in current.items():
        if field in ("lux", "temp"):
            reading[field] = round(current[field], 1)
        else:
            delta = random.uniform(-NOISE[field], NOISE[field])
            reading[field] = round(current[field] + delta, 1)

    reading["ts"] = int(time.time())
    return reading


def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"[SIM] Connected to broker — publishing to {TOPIC_DATA}")
    client.publish(TOPIC_STATUS, '"online"', retain=True)


def run(interval: int, drift: bool):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if MQTT_USER:
        client.username_pw_set(MQTT_USER, MQTT_PASS)

    client.will_set(TOPIC_STATUS, '"offline"', retain=True)
    client.on_connect = on_connect

    print(f"[SIM] Connecting to {MQTT_HOST}:{MQTT_PORT} ...")
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
    client.loop_start()

    try:
        while True:
            payload = next_reading(drift, interval)
            msg = json.dumps(payload)
            result = client.publish(TOPIC_DATA, msg, qos=1)
            result.wait_for_publish(timeout=5)
            print(f"[SIM] Published: {msg}")
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n[SIM] Stopped.")
        client.publish(TOPIC_STATUS, '"offline"', retain=True)
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ESP32 MQTT Simulator")
    parser.add_argument("--interval", type=int, default=30, help="Publish interval seconds (default 30)")
    parser.add_argument("--drift",    action="store_true",  help="Simulate worsening air quality over time")
    parser.add_argument("--host",     default=MQTT_HOST,    help="MQTT broker host")
    parser.add_argument("--user",     default=MQTT_USER,    help="MQTT username")
    parser.add_argument("--password", default=MQTT_PASS,    help="MQTT password")
    args = parser.parse_args()

    MQTT_HOST = args.host
    MQTT_USER = args.user
    MQTT_PASS = args.password

    run(args.interval, args.drift)
