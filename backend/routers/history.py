from fastapi import APIRouter, Query
import db

router = APIRouter()


@router.get("/api/history")
def get_history(
    station_id: str = "station01",
    start: str = Query(default="-1h", description="Flux duration hoặc RFC3339, e.g. -1h, -24h, 2024-01-01T00:00:00Z"),
    stop: str = Query(default="now()", description="Flux stop time"),
    field: str | None = Query(default=None, description="Lọc theo field: temp, humid, co2, ..."),
):
    rows = db.query_history(station_id, start, stop, field)
    return {"station_id": station_id, "count": len(rows), "data": rows}
