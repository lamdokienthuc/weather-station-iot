from fastapi import APIRouter, HTTPException
import mqtt_client
import db
from services import aqi, heat_index, alert

router = APIRouter()


def _get_latest(station_id: str) -> dict:
    data = mqtt_client.latest_data.get(station_id) or db.query_latest(station_id)
    if not data:
        raise HTTPException(status_code=404, detail="No data yet")
    return data


@router.get("/api/stats/aqi")
def get_aqi(station_id: str = "station01"):
    data = _get_latest(station_id)
    result = aqi.compute(data.get("pm25"), data.get("pm10"))
    return {"station_id": station_id, "ts": data.get("ts"), **result}


@router.get("/api/stats/heat_index")
def get_heat_index(station_id: str = "station01"):
    data = _get_latest(station_id)
    result = heat_index.compute(data.get("temp"), data.get("humid"))
    return {"station_id": station_id, "ts": data.get("ts"), **result}


@router.get("/api/stats/alerts")
def get_alerts(station_id: str = "station01"):
    data = _get_latest(station_id)
    alerts = alert.check(data)
    return {"station_id": station_id, "ts": data.get("ts"), "alerts": alerts}


@router.get("/api/stations")
def get_stations():
    stations = []
    for sid, status in mqtt_client.station_status.items():
        latest = mqtt_client.latest_data.get(sid)
        stations.append({
            "station_id": sid,
            "status": status,
            "last_ts": latest.get("ts") if latest else None,
        })
    if not stations:
        stations = [{"station_id": "station01", "status": "unknown", "last_ts": None}]
    return {"stations": stations}
