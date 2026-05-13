"""AQI calculation per US EPA NowCast method."""

# Breakpoints: (C_low, C_high, I_low, I_high)
_PM25_BP = [
    (0.0,  12.0,   0,  50),
    (12.1, 35.4,  51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 150.4, 151, 200),
    (150.5, 250.4, 201, 300),
    (250.5, 350.4, 301, 400),
    (350.5, 500.4, 401, 500),
]

_PM10_BP = [
    (0,   54,    0,  50),
    (55,  154,  51, 100),
    (155, 254, 101, 150),
    (255, 354, 151, 200),
    (355, 424, 201, 300),
    (425, 504, 301, 400),
    (505, 604, 401, 500),
]

_LEVELS = [
    (0,   50,  "Tốt",                        "Chất lượng không khí tốt, an toàn hoạt động ngoài trời."),
    (51,  100, "Trung bình",                  "Chất lượng chấp nhận được, người nhạy cảm nên hạn chế ở ngoài lâu."),
    (101, 150, "Không tốt (nhóm nhạy cảm)",  "Nhóm nhạy cảm (trẻ em, người già, bệnh hô hấp) nên hạn chế ra ngoài."),
    (151, 200, "Có hại",                      "Mọi người có thể bị ảnh hưởng, hạn chế hoạt động ngoài trời."),
    (201, 300, "Rất có hại",                  "Cảnh báo sức khỏe. Tránh hoạt động ngoài trời."),
    (301, 500, "Nguy hiểm",                   "Tình trạng khẩn cấp, toàn bộ dân số bị ảnh hưởng."),
]


def _calc(concentration: float, breakpoints: list) -> int | None:
    for c_lo, c_hi, i_lo, i_hi in breakpoints:
        if c_lo <= concentration <= c_hi:
            return round((i_hi - i_lo) / (c_hi - c_lo) * (concentration - c_lo) + i_lo)
    return None


def _level(aqi: int) -> tuple[str, str]:
    for lo, hi, label, advice in _LEVELS:
        if lo <= aqi <= hi:
            return label, advice
    return "Nguy hiểm", "Tình trạng khẩn cấp."


def compute(pm25: float | None, pm10: float | None) -> dict:
    aqi_pm25 = _calc(round(pm25, 1), _PM25_BP) if pm25 is not None else None
    aqi_pm10 = _calc(round(pm10), _PM10_BP) if pm10 is not None else None

    candidates = [v for v in [aqi_pm25, aqi_pm10] if v is not None]
    if not candidates:
        return {"aqi": None, "level": None, "advice": None, "pm25_aqi": None, "pm10_aqi": None}

    aqi = max(candidates)
    level, advice = _level(aqi)
    return {
        "aqi": aqi,
        "level": level,
        "advice": advice,
        "pm25_aqi": aqi_pm25,
        "pm10_aqi": aqi_pm10,
    }
