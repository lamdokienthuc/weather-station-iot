"""Threshold alert checker. Returns list of triggered alerts for a payload."""

THRESHOLDS = {
    "pm25":  {"warn": 35.4,  "danger": 55.4,  "unit": "µg/m³", "label": "PM2.5"},
    "pm10":  {"warn": 154,   "danger": 254,   "unit": "µg/m³", "label": "PM10"},
    "co2":   {"warn": 1000,  "danger": 2000,  "unit": "ppm",   "label": "CO₂"},
    "noise": {"warn": 70,    "danger": 85,    "unit": "dB",    "label": "Tiếng ồn"},
    "temp":  {"warn": 35,    "danger": 40,    "unit": "°C",    "label": "Nhiệt độ"},
    "humid": {"warn": 90,    "danger": 95,    "unit": "%RH",   "label": "Độ ẩm"},
}


def check(payload: dict) -> list[dict]:
    alerts = []
    for field, cfg in THRESHOLDS.items():
        val = payload.get(field)
        if val is None:
            continue
        if val >= cfg["danger"]:
            alerts.append({"field": field, "label": cfg["label"], "value": val,
                           "unit": cfg["unit"], "severity": "danger"})
        elif val >= cfg["warn"]:
            alerts.append({"field": field, "label": cfg["label"], "value": val,
                           "unit": cfg["unit"], "severity": "warn"})
    return alerts
