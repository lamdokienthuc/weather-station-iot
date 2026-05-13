"""Heat Index (Rothfusz regression) — valid for T >= 27°C and RH >= 40%."""


def compute(temp: float | None, humid: float | None) -> dict:
    if temp is None or humid is None:
        return {"heat_index": None, "level": None, "advice": None}

    t, h = temp, humid

    if t < 27 or h < 40:
        return {"heat_index": round(t, 1), "level": "Bình thường", "advice": "Điều kiện nhiệt dễ chịu."}

    hi = (
        -8.78469475556
        + 1.61139411 * t
        + 2.33854883889 * h
        - 0.14611605 * t * h
        - 0.012308094 * t**2
        - 0.0164248277778 * h**2
        + 0.002211732 * t**2 * h
        + 0.00072546 * t * h**2
        - 0.000003582 * t**2 * h**2
    )

    if hi < 27:
        level, advice = "Bình thường", "Điều kiện nhiệt dễ chịu."
    elif hi < 32:
        level, advice = "Thận trọng", "Mệt mỏi có thể xảy ra khi hoạt động ngoài trời lâu."
    elif hi < 41:
        level, advice = "Thận trọng cao", "Chuột rút và kiệt sức do nhiệt có thể xảy ra."
    elif hi < 54:
        level, advice = "Nguy hiểm", "Nguy cơ sốc nhiệt cao, hạn chế ra ngoài."
    else:
        level, advice = "Rất nguy hiểm", "Nguy cơ sốc nhiệt rất cao, ở trong nhà có điều hòa."

    return {"heat_index": round(hi, 1), "level": level, "advice": advice}
