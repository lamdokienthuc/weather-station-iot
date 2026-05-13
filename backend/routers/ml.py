from fastapi import APIRouter, HTTPException
import db
import mqtt_client
from services.ml import anomaly, forecast, rain

router = APIRouter(prefix="/api/ml", tags=["ml"])

_FORECAST_FIELDS = ["temp", "humid", "pm25"]


def _recent_window(station_id: str, minutes: int) -> list[dict]:
    try:
        rows = db.query_history(station_id, f"-{minutes}m", "now()")
        if rows:
            return rows
    except Exception:
        pass
    latest = mqtt_client.latest_data.get(station_id)
    return [latest] if latest else []


@router.get("/anomaly")
def get_anomaly(station_id: str = "station01"):
    """Anomaly score of the last ~10 readings (5 min window)."""
    window = _recent_window(station_id, minutes=10)
    if not window:
        raise HTTPException(status_code=404, detail="No data available")
    result = anomaly.score(window[-10:])
    return {"station_id": station_id, **result}


@router.get("/forecast")
def get_forecast(station_id: str = "station01", field: str = "temp", hours: int = 3):
    """Forecast a sensor field for N hours ahead (30-min steps)."""
    if field not in _FORECAST_FIELDS:
        raise HTTPException(status_code=400, detail=f"field must be one of {_FORECAST_FIELDS}")
    if not (1 <= hours <= 6):
        raise HTTPException(status_code=400, detail="hours must be between 1 and 6")
    history = _recent_window(station_id, minutes=24 * 60)  # 24h
    steps = hours * 2  # 2 steps per hour at 30-min resolution
    result = forecast.predict(history, field, steps)
    return {"station_id": station_id, **result}


@router.get("/rain")
def get_rain(station_id: str = "station01"):
    """Rain probability for the next 1–2 hours."""
    window = _recent_window(station_id, minutes=360)  # 6h
    if not window:
        raise HTTPException(status_code=404, detail="No data available")
    result = rain.predict(window)
    return {"station_id": station_id, **result}


@router.post("/retrain")
def retrain():
    """Placeholder — run notebooks offline then redeploy model files."""
    return {
        "status": "not_implemented",
        "message": "Chạy notebooks train offline, copy file .pkl vào models/ rồi restart backend.",
    }
