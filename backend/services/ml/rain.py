import joblib
from pathlib import Path
from .data_prep import rain_features

MODEL_PATH = Path(__file__).resolve().parent.parent.parent / "models" / "rain_model.pkl"

_model = None

_LEVELS = [
    (0.0, 0.35, "Thấp",       "Khả năng mưa thấp, trời quang ổn."),
    (0.35, 0.65, "Trung bình", "Có thể có mưa trong 1–2 giờ tới."),
    (0.65, 1.01, "Cao",        "Khả năng cao sẽ có mưa trong 1–2 giờ tới."),
]


def _load():
    global _model
    _model = joblib.load(MODEL_PATH) if MODEL_PATH.exists() else None


def _get_level(prob: float) -> tuple[str, str]:
    for lo, hi, label, advice in _LEVELS:
        if lo <= prob < hi:
            return label, advice
    return _LEVELS[-1][2], _LEVELS[-1][3]


def predict(window: list[dict]) -> dict:
    """
    Rain probability for the next 1–2 hours from recent sensor readings.
    window: list of dicts oldest-first.
    """
    if _model is None:
        return {"status": "not_trained", "probability": None, "level": None, "advice": None}
    features = rain_features(window)
    if features is None:
        return {"status": "insufficient_data", "probability": None, "level": None, "advice": None}
    proba = float(_model.predict_proba(features)[0][1])
    level, advice = _get_level(proba)
    return {
        "status": "ok",
        "probability": round(proba, 3),
        "level": level,
        "advice": advice,
    }


_load()
