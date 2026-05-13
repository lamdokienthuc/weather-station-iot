from dotenv import load_dotenv
import os

load_dotenv()

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASS = os.getenv("MQTT_PASS", "")
MQTT_TOPIC_DATA = os.getenv("MQTT_TOPIC_DATA", "weather/+/data")
MQTT_TOPIC_STATUS = os.getenv("MQTT_TOPIC_STATUS", "weather/+/status")

INFLUX_URL = os.getenv("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "")
INFLUX_ORG = os.getenv("INFLUX_ORG", "weather_org")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "weather")
