from fastapi import APIRouter, HTTPException
import db
import mqtt_client

router = APIRouter()


@router.get("/api/current")
def get_current(station_id: str = "station01"):
    data = mqtt_client.latest_data.get(station_id) or db.query_latest(station_id)
    if not data:
        raise HTTPException(status_code=404, detail="No data yet")
    return data
