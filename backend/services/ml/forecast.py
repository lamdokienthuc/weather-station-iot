import joblib
import pandas as pd
from pathlib import Path

MODELS_DIR = Path(__file__).resolve().parent.parent.parent / "models"
SUPPORTED_FIELDS = ["temp", "humid", "pm25"]

_models: dict = {}


def _load(field: str):
    path = MODELS_DIR / f"forecast_{field}.pkl"
    _models[field] = joblib.load(path) if path.exists() else None


def _ensure_loaded(field: str):
    if field not in _models:
        _load(field)


def predict(history: list[dict], field: str, steps: int) -> dict:
    """
    Forecast `field` for `steps` x 30-min periods ahead using Prophet.
    history: list of dicts oldest-first, each with 'ts' and field values.
    Returns dict with forecast list [{ts, value, lower, upper}].
    """
    _ensure_loaded(field)
    model = _models.get(field)
    if model is None:
        return {"status": "not_trained", "field": field, "forecast": None}
    if len(history) < 2:
        return {"status": "insufficient_data", "field": field, "forecast": None}

    df = pd.DataFrame([
        {
            "ds": pd.Timestamp(r["ts"], unit="s", tz="UTC").tz_convert(None),
            "y": float(r[field]),
        }
        for r in history
        if r.get(field) is not None
    ])
    if df.empty:
        return {"status": "insufficient_data", "field": field, "forecast": None}

    future = model.make_future_dataframe(periods=steps, freq="30min")
    fc = model.predict(future)
    tail = fc.tail(steps)[["ds", "yhat", "yhat_lower", "yhat_upper"]]
    forecast = [
        {
            "ts": int(row.ds.timestamp()),
            "value": round(row.yhat, 2),
            "lower": round(row.yhat_lower, 2),
            "upper": round(row.yhat_upper, 2),
        }
        for row in tail.itertuples()
    ]
    return {"status": "ok", "field": field, "forecast": forecast}


for _f in SUPPORTED_FIELDS:
    _load(_f)
