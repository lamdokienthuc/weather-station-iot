# CLAUDE_ML.md — Tích hợp Machine Learning vào Trạm quan trắc thời tiết IoT

Tài liệu ghi lại các quyết định thiết kế và thảo luận về việc tích hợp ML vào dự án.
Đọc cùng với `CLAUDE.md` gốc để có đủ context.

---

## 1. Bối cảnh & Động lực

Dự án hiện tại đã có đủ pipeline IoT: ESP32 → MQTT → Backend → InfluxDB → Dashboard.
Giai đoạn tiếp theo là bổ sung **lớp Machine Learning** để nâng cấp từ "hiển thị số đo thô" lên "phân tích và dự báo thông minh".

**Mục tiêu ML**: độ chính xác cao (nghiên cứu), không chỉ để demo UI.

---

## 2. Giới hạn đã xác định

> **Quan trọng — đọc trước khi thiết kế model.**

Dự báo thời tiết chuyên nghiệp (mưa ngày mai, bão tuần tới...) cần dữ liệu địa lý diện rộng — hàng trăm trạm đo, ảnh vệ tinh, radar mưa. **Một trạm đơn lẻ không đủ để làm điều đó**, dù dùng model nào đi nữa.

Những gì **khả thi và có giá trị thực sự** với 1 trạm:

| Bài toán | Khả thi | Lý do |
|---|---|---|
| Dự báo ngắn hạn thông số (1–3 giờ) | ✅ Rất khả thi | Time-series 1 trạm là bài toán kinh điển |
| Phát hiện bất thường | ✅ Rất khả thi | Unsupervised, không cần label thật |
| Phân loại chất lượng môi trường | ✅ Dễ làm | Tabular classification đơn giản |
| Dự đoán mưa ngắn hạn (1–2h) | ⚠️ Trung bình | Phần khó là tạo dataset có nhãn |
| Dự báo thời tiết dài hạn | ❌ Không khả thi | Cần nhiều trạm + vệ tinh |

---

## 3. Ba module ML đã chốt

### Module A — Anomaly Detection

**Bài toán**: Phát hiện giá trị bất thường — cảm biến lỗi, ô nhiễm đột biến, thời tiết cực đoan.

```
Approach : Isolation Forest + rolling statistics
Input    : window 10 mẫu gần nhất (~5 phút)
Output   : anomaly_score (0–1) + nhãn normal / warning / critical
Metric   : precision/recall trên tập synthetic anomalies
```

**Điểm mạnh**: Unsupervised — không cần label thật. Tự sinh anomaly vào data để evaluate.

**Ưu tiên**: Làm trước nhất vì không phụ thuộc vào lượng data.

---

### Module B — Time-series Forecast

**Bài toán**: Dự báo nhiệt độ, độ ẩm, PM2.5 trong 1–3 giờ tới.

```
Approach : 2 tầng
  Tầng 1 (baseline) : Prophet — tự xử lý trend + seasonality, ít feature engineering
  Tầng 2 (nâng cao) : LSTM   — sau khi có đủ data thật (>2 tuần từ cảm biến)

Input    : 48 mẫu quá khứ (24 giờ với tần suất 30 phút/mẫu)
Output   : forecast 6 bước tiếp theo + confidence interval
Metric   : MAE, RMSE, MAPE — validate bằng Open-Meteo ground truth
```

**Lý do chọn Prophet trước**: Không cần nhiều feature engineering, tự xử lý daily/weekly seasonality, phù hợp khi data còn ít.

---

### Module C — Rain Prediction

**Bài toán**: Phân loại khả năng mưa trong 1–2 giờ tới.

```
Approach : XGBoost classifier
Input    : [press_delta_3h, humid, temp, lux_delta_1h, pm25]
Output   : xác suất mưa (0–1) + mức Thấp / Trung bình / Cao
Metric   : AUC-ROC, F1-score

Label strategy:
  - Lấy precipitation data từ Open-Meteo API (>0.5mm/h → mưa)
  - Dùng làm ground truth để gán nhãn
  - Kết quả: dataset có nhãn nhiều năm, không cần thu thập thủ công
```

**Lý do chọn XGBoost thay vì Random Forest**: Tốt hơn cho tabular data có correlation cao giữa các feature (áp suất và độ ẩm rất tương quan khi sắp mưa).

---

## 4. Nguồn dữ liệu

### Quyết định: Dùng Open-Meteo trực tiếp, không merge với Simulator

Simulator và Open-Meteo phục vụ **2 mục đích hoàn toàn khác nhau**:

| | Open-Meteo | Simulator |
|---|---|---|
| Dùng cho | Train + validate ML model | Giả lập luồng MQTT realtime |
| Bản chất | Data thật HCMC, nhiều năm lịch sử | Dữ liệu nhân tạo, chu kỳ ngày/đêm |
| Vai trò ML | Dataset | Không liên quan đến ML |

**Merge là không cần thiết** — hai thứ chạy song song, độc lập nhau.

### Open-Meteo API

- **Endpoint thời tiết**: `archive-api.open-meteo.com/v1/archive`
- **Endpoint chất lượng không khí**: `air-quality-api.open-meteo.com/v1/air-quality`
- **Miễn phí, không cần API key**
- **Tọa độ TP.HCM**: lat=10.8231, lon=106.6297
- **Khoảng thời gian lấy**: 2023–2024 (2 năm, ~17,500 điểm dữ liệu hourly)

### Mapping biến Open-Meteo → field dự án

| Open-Meteo variable | Field dự án | Đơn vị |
|---|---|---|
| `temperature_2m` | `temp` | °C |
| `relative_humidity_2m` | `humid` | %RH |
| `surface_pressure` | `press` | hPa |
| `precipitation` | nhãn mưa | mm/h |
| `pm2_5` | `pm25` | µg/m³ |
| `pm10` | `pm10` | µg/m³ |
| `shortwave_radiation` | proxy `lux` | W/m² |
| `carbon_dioxide` | proxy `co2` | ppm |
| `wind_speed_10m` | feature phụ | m/s |
| `cloud_cover` | feature phụ | % |

> **Lưu ý**: `noise` (tiếng ồn) không có trong Open-Meteo — sẽ dùng synthetic noise hoặc bỏ khỏi feature set.

---

## 5. Kiến trúc tích hợp vào hệ thống

### Cấu trúc thư mục bổ sung

```
backend/
├── services/
│   └── ml/
│       ├── __init__.py
│       ├── anomaly.py        # Module A: Isolation Forest
│       ├── forecast.py       # Module B: Prophet → LSTM
│       ├── rain.py           # Module C: XGBoost
│       └── data_prep.py      # Feature engineering chung
├── models/                   # File model đã train (không commit lên git)
│   ├── anomaly_model.pkl
│   ├── forecast_temp.pkl
│   ├── forecast_humid.pkl
│   ├── forecast_pm25.pkl
│   └── rain_model.pkl
├── routers/
│   └── ml.py                 # Endpoints ML mới
└── notebooks/                # Train offline — không deploy lên server
    ├── 01_data_collection.ipynb
    ├── 02_anomaly_detection.ipynb
    ├── 03_forecast.ipynb
    └── 04_rain_prediction.ipynb
```

### REST API endpoints mới

| Method | Path | Mô tả |
|---|---|---|
| GET | `/api/ml/anomaly` | Anomaly score của 10 mẫu gần nhất |
| GET | `/api/ml/forecast?field=temp&hours=3` | Dự báo thông số N giờ tới |
| GET | `/api/ml/rain` | Xác suất mưa hiện tại (0–1) + mức |
| POST | `/api/ml/retrain` | Trigger retrain model (admin only) |

### Luồng tích hợp

```
MQTT message đến
       │
       ▼
mqtt_client.py (đã có)
       │
       ├──▶ InfluxDB (lưu lịch sử)
       ├──▶ ws_manager.broadcast() (realtime dashboard)
       └──▶ services/ml/anomaly.py → anomaly_score
                  │
                  └──▶ nếu score cao → alert.py → Telegram (tùy chọn)

REST request /api/ml/forecast
       │
       ▼
routers/ml.py
       │
       ├── query InfluxDB lấy 48 mẫu gần nhất
       └── services/ml/forecast.py → trả về forecast array
```

---

## 6. Lộ trình triển khai

### Giai đoạn 1 — Data Foundation (làm ngay, không cần cảm biến)

- [ ] Viết `notebooks/01_data_collection.ipynb`
  - Gọi Open-Meteo API lấy data 2023–2024
  - Xử lý missing values, outliers
  - Lưu ra `data/raw/hcmc_weather_2023_2024.csv`
  - EDA cơ bản: distribution, correlation, seasonality
- [ ] Xác nhận data quality trước khi train

### Giai đoạn 2 — Module A: Anomaly Detection

- [ ] `notebooks/02_anomaly_detection.ipynb`
  - Feature engineering: rolling mean, rolling std, delta
  - Train Isolation Forest
  - Sinh synthetic anomalies để evaluate
  - Tune contamination parameter
  - Export model → `models/anomaly_model.pkl`
- [ ] `backend/services/ml/anomaly.py`
- [ ] `backend/routers/ml.py` endpoint `/api/ml/anomaly`
- [ ] Hiển thị anomaly score trên Dashboard

### Giai đoạn 3 — Module C: Rain Prediction

- [ ] `notebooks/04_rain_prediction.ipynb`
  - Gán nhãn mưa từ Open-Meteo precipitation
  - Feature engineering: pressure delta 3h, humidity trend
  - Train XGBoost, GridSearchCV tune hyperparameter
  - Evaluate AUC-ROC, F1
  - Export model → `models/rain_model.pkl`
- [ ] Tích hợp backend + frontend

### Giai đoạn 4 — Module B: Time-series Forecast

- [ ] `notebooks/03_forecast.ipynb`
  - Train Prophet cho temp, humid, pm25
  - Validate bằng walk-forward cross-validation
  - Evaluate MAE, RMSE, MAPE
  - Export model
- [ ] Sau khi có cảm biến thật (>2 tuần data): nâng lên LSTM

---

## 7. Thư viện Python cần thêm vào requirements.txt

```
# Machine Learning
scikit-learn          # Isolation Forest, preprocessing
xgboost               # Rain prediction
prophet               # Time-series forecast (cài riêng: pip install prophet)
joblib                # Serialize/deserialize model (.pkl)

# Data
pandas
numpy

# Notebooks (chỉ cho môi trường dev, không cần trên server)
jupyter
matplotlib
seaborn
```

> **Lưu ý**: Prophet cần cài riêng do có dependency phức tạp (pystan). Xem hướng dẫn tại [facebook.github.io/prophet](https://facebook.github.io/prophet/docs/installation.html).

---

## 8. Lưu ý quan trọng

- **Không commit file model** (`.pkl`, `.pt`) lên git — dùng `.gitignore`. Model có thể nặng hàng trăm MB.
- **Không commit data thô** — lưu local hoặc dùng DVC nếu cần version control data.
- **Retrain định kỳ**: Model train từ Open-Meteo sẽ kém chính xác hơn khi có data thật từ cảm biến. Lên kế hoạch retrain sau khi thu đủ data thật (~2–4 tuần).
- **Model serving**: Load model một lần lúc FastAPI startup (dùng `lifespan`), không load lại mỗi request.
- **Fallback**: Nếu model chưa được train hoặc file `.pkl` không tồn tại, endpoint trả về `503 Model not available` thay vì crash.
- **Noise feature**: Tiếng ồn (`noise`) không có trong Open-Meteo. Khi train với data thật từ cảm biến, cần retrain toàn bộ model để thêm feature này vào.

---

## 9. Trạng thái triển khai (cập nhật 2026-05-08)

| Module | Thiết kế | Notebook | Backend | Frontend |
|---|---|---|---|---|
| A — Anomaly Detection | ✅ | ⬜ | ⬜ | ⬜ |
| B — Time-series Forecast | ✅ | ⬜ | ⬜ | ⬜ |
| C — Rain Prediction | ✅ | ⬜ | ⬜ | ⬜ |
| Data collection (Open-Meteo) | ✅ | ⬜ | — | — |
