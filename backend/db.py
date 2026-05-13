from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from datetime import datetime, timezone
import config

_client = InfluxDBClient(url=config.INFLUX_URL, token=config.INFLUX_TOKEN, org=config.INFLUX_ORG)
_write_api = _client.write_api(write_options=SYNCHRONOUS)
_query_api = _client.query_api()

FIELDS = ["temp", "humid", "noise", "lux", "press", "co2", "pm25", "pm10"]


def write_measurement(station_id: str, payload: dict):
    ts_unix = payload.get("ts")
    ts = datetime.fromtimestamp(ts_unix, tz=timezone.utc) if ts_unix else datetime.now(tz=timezone.utc)

    point = Point("weather").tag("station_id", station_id)
    for field in FIELDS:
        if field in payload:
            point = point.field(field, float(payload[field]))
    point = point.time(ts, WritePrecision.S)

    _write_api.write(bucket=config.INFLUX_BUCKET, org=config.INFLUX_ORG, record=point)


def query_latest(station_id: str) -> dict | None:
    flux = f'''
from(bucket: "{config.INFLUX_BUCKET}")
  |> range(start: -10m)
  |> filter(fn: (r) => r._measurement == "weather" and r.station_id == "{station_id}")
  |> last()
  |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
'''
    tables = _query_api.query(flux, org=config.INFLUX_ORG)
    for table in tables:
        for record in table.records:
            row = {k: record.values.get(k) for k in FIELDS if record.values.get(k) is not None}
            row["ts"] = int(record.get_time().timestamp())
            row["station_id"] = station_id
            return row
    return None


def query_history(station_id: str, start: str, stop: str, field: str | None = None) -> list[dict]:
    field_filter = f'|> filter(fn: (r) => r._field == "{field}")' if field else ""
    flux = f'''
from(bucket: "{config.INFLUX_BUCKET}")
  |> range(start: {start}, stop: {stop})
  |> filter(fn: (r) => r._measurement == "weather" and r.station_id == "{station_id}")
  {field_filter}
  |> pivot(rowKey:["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> sort(columns: ["_time"])
'''
    results = []
    tables = _query_api.query(flux, org=config.INFLUX_ORG)
    for table in tables:
        for record in table.records:
            row = {k: record.values.get(k) for k in FIELDS if record.values.get(k) is not None}
            row["ts"] = int(record.get_time().timestamp())
            results.append(row)
    return results
