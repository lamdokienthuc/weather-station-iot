import numpy as np
from typing import Optional

SENSOR_FIELDS = ["temp", "humid", "noise", "lux", "press", "co2", "pm25", "pm10"]
RAIN_FEATURE_NAMES = ["press_delta_3h", "humid", "temp", "lux_delta_1h", "pm25"]


def _safe(record: dict, field: str) -> float:
    val = record.get(field)
    return float(val) if val is not None else 0.0


def anomaly_features(window: list[dict]) -> Optional[np.ndarray]:
    """
    Feature vector for Isolation Forest from a rolling window of readings.
    window: list of dicts oldest-first, minimum 2 samples.
    Returns (1, 16) array: [raw_latest(8), z_score(8)] or None.
    """
    if len(window) < 2:
        return None
    arr = np.array([[_safe(r, f) for f in SENSOR_FIELDS] for r in window], dtype=float)
    mean = arr.mean(axis=0)
    std = arr.std(axis=0) + 1e-6
    latest = arr[-1]
    z_scores = (latest - mean) / std
    return np.concatenate([latest, z_scores]).reshape(1, -1)


def rain_features(window: list[dict]) -> Optional[np.ndarray]:
    """
    Feature vector for XGBoost rain classifier.
    window: list of dicts oldest-first, at least 2 samples.
    Returns (1, 5) array: [press_delta_3h, humid, temp, lux_delta_1h, pm25] or None.
    """
    if len(window) < 2:
        return None
    pressures = [_safe(r, "press") for r in window]
    humids = [_safe(r, "humid") for r in window]
    luxs = [_safe(r, "lux") for r in window]
    pm25s = [_safe(r, "pm25") for r in window]
    temps = [_safe(r, "temp") for r in window]

    # 3-hour pressure delta: ~6 steps back at 30 min/sample
    idx_3h = max(0, len(pressures) - 7)
    press_delta_3h = pressures[-1] - pressures[idx_3h]

    # 1-hour lux delta: ~2 steps back at 30 min/sample
    idx_1h = max(0, len(luxs) - 3)
    lux_delta_1h = luxs[-1] - luxs[idx_1h]

    return np.array([[press_delta_3h, humids[-1], temps[-1], lux_delta_1h, pm25s[-1]]])
