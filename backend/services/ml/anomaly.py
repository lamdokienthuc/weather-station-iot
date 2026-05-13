import joblib
import numpy as np
from pathlib import Path
from .data_prep import anomaly_features

MODEL_PATH = Path(__file__).resolve().parent.parent.parent / "models" / "anomaly_model.pkl"

_model = None


def _load():
    global _model
    if not MODEL_PATH.exists():
        _model = None
        return
    loaded = joblib.load(MODEL_PATH)
    # Support both plain Pipeline and artifact dict {'model': pipeline, ...}
    _model = loaded['model'] if isinstance(loaded, dict) else loaded


def _score_to_label(score: float) -> str:
    if score < 0.35:
        return "normal"
    if score < 0.65:
        return "warning"
    return "critical"


def score(window: list[dict]) -> dict:
    """
    Anomaly detection on a window of recent readings.
    IsolationForest decision_function: high = normal, low = anomalous.
    Normalized to 0-1 where 1 = most anomalous.
    """
    if _model is None:
        return {"status": "not_trained", "anomaly_score": None, "label": None}
    features = anomaly_features(window)
    if features is None:
        return {"status": "insufficient_data", "anomaly_score": None, "label": None}
    raw = float(_model.decision_function(features)[0])
    # decision_function range ~[-0.5, 0.5]; flip so anomalous = high
    normalized = float(np.clip(0.5 - raw, 0.0, 1.0))
    return {
        "status": "ok",
        "anomaly_score": round(normalized, 3),
        "label": _score_to_label(normalized),
    }


_load()
