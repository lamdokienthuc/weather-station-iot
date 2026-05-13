import json
import asyncio
import threading
import paho.mqtt.client as mqtt
import config
import db
from ws_manager import manager

# station_id -> "online" | "offline"
station_status: dict[str, str] = {}
# station_id -> latest payload dict
latest_data: dict[str, dict] = {}

_loop: asyncio.AbstractEventLoop | None = None


def _extract_station_id(topic: str) -> str:
    # topic pattern: weather/{station_id}/data  or  weather/{station_id}/status
    parts = topic.split("/")
    return parts[1] if len(parts) >= 2 else "unknown"


def _on_connect(client, userdata, flags, reason_code, properties=None):
    client.subscribe(config.MQTT_TOPIC_DATA, qos=1)
    client.subscribe(config.MQTT_TOPIC_STATUS, qos=1)
    print(f"[MQTT] Connected, subscribed to {config.MQTT_TOPIC_DATA} and {config.MQTT_TOPIC_STATUS}")


def _on_message(client, userdata, msg):
    topic = msg.topic
    station_id = _extract_station_id(topic)

    if topic.endswith("/status"):
        status = msg.payload.decode().strip('"')
        station_status[station_id] = status
        if _loop:
            asyncio.run_coroutine_threadsafe(
                manager.broadcast({"type": "status", "station_id": station_id, "status": status}),
                _loop,
            )
        return

    if topic.endswith("/data"):
        try:
            payload = json.loads(msg.payload.decode())
        except json.JSONDecodeError:
            print(f"[MQTT] Bad JSON from {topic}")
            return

        # dedupe: skip if ts already stored
        prev = latest_data.get(station_id)
        if prev and prev.get("ts") == payload.get("ts"):
            return

        latest_data[station_id] = payload

        try:
            db.write_measurement(station_id, payload)
        except Exception as e:
            print(f"[MQTT] InfluxDB write error: {e}")

        broadcast_payload = {**payload, "type": "data", "station_id": station_id}
        if _loop:
            asyncio.run_coroutine_threadsafe(
                manager.broadcast(broadcast_payload),
                _loop,
            )


def start_mqtt(loop: asyncio.AbstractEventLoop):
    global _loop
    _loop = loop

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if config.MQTT_USER:
        client.username_pw_set(config.MQTT_USER, config.MQTT_PASS)

    client.on_connect = _on_connect
    client.on_message = _on_message

    try:
        client.connect(config.MQTT_HOST, config.MQTT_PORT, keepalive=60)
        print(f"[MQTT] Connecting to {config.MQTT_HOST}:{config.MQTT_PORT}")
    except Exception as e:
        print(f"[MQTT] Could not connect: {e} — will retry in background")

    thread = threading.Thread(target=client.loop_forever, daemon=True)
    thread.start()
