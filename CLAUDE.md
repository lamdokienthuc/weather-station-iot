# CLAUDE.md — Trạm quan trắc thời tiết IoT

Tài liệu thiết kế và context dự án. Đọc file này trước khi viết code để nắm scope, kiến trúc và các quy ước đã chốt.

---

## 1. Tổng quan dự án

- **Tên**: Trạm quan trắc thời tiết IoT 8 thông số
- **Mục đích**: Đồ án học tập
- **Phạm vi**: Một trạm đặt ngoài trời, có WiFi, đo và đẩy realtime lên dashboard web
- **Điểm khác biệt**: Không chỉ hiện số đo thô — có tính các chỉ số tổng hợp (AQI, Heat Index), cảnh báo ngưỡng, lưu lịch sử để vẽ biểu đồ xu hướng

## 2. Stack công nghệ đã chốt

| Tầng | Công nghệ | Ghi chú |
|---|---|---|
| Cảm biến | ES-INTEGRATE-ODR-01 (EPCB) | 8 thông số, RS485 Modbus RTU |
| MCU firmware | ESP32 + Arduino framework | C++, dùng PlatformIO hoặc Arduino IDE |
| Giao tiếp cảm biến | MAX485 (TTL ↔ RS485) | Module rẻ, đủ cho đồ án |
| Truyền dữ liệu | MQTT qua WiFi | QoS 1, có LWT |
| MQTT broker | Mosquitto self-host | Chạy trên laptop cá nhân |
| Backend | Python — FastAPI + paho-mqtt | Async, có WebSocket built-in |
| Database | InfluxDB 2.x | Time-series, chạy local |
| Frontend | React + chart library | Recharts hoặc ApexCharts |

## 3. Kiến trúc hệ thống

Pattern: **Pub/Sub MQTT** chuẩn IoT.

```
ESP32 ──publish──▶ Mosquitto ──subscribe──▶ Backend ──▶ InfluxDB
                                                │
                                                └──▶ Web (REST + WebSocket)
```

Vai trò từng tầng:

- **ESP32**: chỉ làm publisher. Đọc Modbus → publish JSON → quên.
- **Mosquitto**: trung gian routing, không lưu data lâu dài.
- **Backend Python**: subscribe MQTT → ghi InfluxDB → broadcast WebSocket cho web. Đồng thời serve REST API trả lịch sử.
- **InfluxDB**: lưu time-series để vẽ biểu đồ.
- **Web dashboard**: REST cho lịch sử, WebSocket cho realtime.

## 4. Phần cứng

### 4.1. Danh sách linh kiện

- ESP32 DevKit (ESP32-WROOM-32)
- Module MAX485 (TTL ↔ RS485)
- Cảm biến ES-INTEGRATE-ODR-01 cấu hình full 8 thông số
- Nguồn 12V/2A cho cảm biến (ODR-01 yêu cầu 10–30V DC)
- Cáp USB cấp cho ESP32 từ laptop
- Dây nối, breadboard hoặc PCB hàn
- Tùy chọn: OLED 0.96" hoặc LCD I2C để hiển thị tại chỗ
- Tùy chọn: hộp nhựa IP65 đựng mạch nếu lắp ngoài trời thật

### 4.2. Sơ đồ đấu nối

```
[ESP32]──UART──[MAX485]──RS485──[ODR-01]──12V──[Nguồn 12V/2A]
   │                                  │
   └─USB 5V                           └─GND chung với MAX485 và ESP32
```

### 4.3. Bảng pin connections

**ESP32 ↔ MAX485:**

| ESP32 | Hướng | MAX485 |
|---|---|---|
| GPIO16 (RX2) | ← | RO |
| GPIO17 (TX2) | → | DI |
| GPIO4 | → | DE + RE (nối chung) |
| 5V | → | VCC |
| GND | → | GND |

**MAX485 ↔ ODR-01:**

| MAX485 | Hướng | ODR-01 (màu dây tiêu chuẩn) |
|---|---|---|
| A | ↔ | A (vàng) |
| B | ↔ | B (xanh) |
| GND | → | GND (đen) |

**Nguồn ODR-01:**

- V+ (đỏ) → nguồn 12V/2A
- GND (đen) → nối chung với GND của MAX485 và ESP32

> ⚠️ **Quan trọng**: GND phải nối chung giữa cảm biến, MAX485 và ESP32. Nếu không chung GND, RS485 sẽ chạy chập chờn, đọc lúc được lúc không — đây là lỗi hay gặp nhất.

## 5. Cảm biến ES-INTEGRATE-ODR-01

### 5.1. Thông số

- 8 đại lượng đo: nhiệt độ, độ ẩm, tiếng ồn, độ sáng, áp suất không khí, CO₂, PM2.5, PM10
- Giao thức: **RS485 Modbus RTU**, 9600 baud, 8N1 (mặc định)
- Nguồn: 10–30V DC
- Vỏ chống nước IP65, dùng được ngoài trời
- Thời gian warm-up: 30–60 giây sau khi cấp nguồn (PM sensor cần thời gian ổn định)

### 5.2. Modbus register map

> Bảng cụ thể lấy từ datasheet EPCB gửi kèm thiết bị. Thông thường 8 thông số nằm liên tiếp ở các thanh ghi `0x0000` trở đi, mỗi thông số chiếm 1 hoặc 2 word. Xác nhận bằng phần mềm Insight Sensor của EPCB hoặc Modbus Poll trước khi code firmware.

### 5.3. Quy ước đơn vị nội bộ

| Đại lượng | Field JSON | Đơn vị |
|---|---|---|
| Nhiệt độ | `temp` | °C |
| Độ ẩm | `humid` | %RH |
| Tiếng ồn | `noise` | dB |
| Độ sáng | `lux` | lux |
| Áp suất | `press` | hPa |
| CO₂ | `co2` | ppm |
| Bụi mịn 2.5µm | `pm25` | µg/m³ |
| Bụi mịn 10µm | `pm10` | µg/m³ |

## 6. Firmware ESP32

### 6.1. Thư viện sử dụng

- `WiFi.h` — kết nối WiFi
- `PubSubClient` hoặc `AsyncMqttClient` — MQTT client
- `ModbusMaster` — đọc Modbus RTU qua RS485
- `ArduinoJson` — build JSON payload
- `time.h` — đồng bộ NTP lấy timestamp

### 6.2. Logic chính

Vòng lặp khoảng 30 giây/chu kỳ:

1. **Boot**: kết nối WiFi → sync NTP → connect MQTT với LWT = `"offline"` trên topic status
2. Publish `"online"` lên topic status (retained = true)
3. **Vòng đo**:
   - Đọc 8 thanh ghi Modbus (timeout 1s, retry 2 lần nếu fail)
   - Trung bình hóa 5 mẫu liên tiếp (giảm nhiễu, mỗi mẫu cách nhau ~200ms)
   - Build JSON payload (xem mục 7.3)
   - Publish lên topic data với QoS 1
   - Delay 30s, loop lại
4. **Background**:
   - WiFi/MQTT auto-reconnect khi rớt kết nối
   - Watchdog timer reset nếu code treo
   - OTA update qua mạng (tùy chọn)

### 6.3. Cấu hình UART2 cho RS485

- Dùng `HardwareSerial Serial2(2)` của ESP32
- RX = GPIO16, TX = GPIO17
- DE/RE control = GPIO4 (HIGH = transmit, LOW = receive)
- `ModbusMaster` hỗ trợ callback `preTransmission` và `postTransmission` để toggle DE/RE tự động

## 7. MQTT

### 7.1. Broker setup (Mosquitto local)

- Cài đặt: Windows `.exe` từ mosquitto.org, Linux `apt install mosquitto`, Mac `brew install mosquitto`
- Port: 1883 (không TLS, đủ cho đồ án trong LAN)
- **Phải bật authentication**: tạo file passwd bằng `mosquitto_passwd`, sửa `mosquitto.conf`:
  ```
  allow_anonymous false
  password_file /etc/mosquitto/passwd
  listener 1883 0.0.0.0
  ```
- Mở port 1883 trên firewall (Windows Defender thường chặn mặc định)
- Tìm IP local của laptop bằng `ipconfig` / `ifconfig` — ESP32 dùng IP này, không phải `localhost`

### 7.2. Topic naming

| Topic | Hướng | Mục đích | Retained |
|---|---|---|---|
| `weather/station01/data` | ESP32 → Backend | Data đo định kỳ | No |
| `weather/station01/status` | ESP32 → Backend | online/offline | Yes |
| `weather/station01/cmd` | Backend → ESP32 | Lệnh cấu hình (tùy chọn) | No |

Cấu trúc phân cấp `weather/{station_id}/{topic}` để sau dễ mở rộng nhiều trạm.

### 7.3. JSON payload format

Topic `weather/station01/data`:

```json
{
  "ts": 1730000000,
  "temp": 28.5,
  "humid": 75,
  "noise": 52,
  "lux": 12000,
  "press": 1013,
  "co2": 420,
  "pm25": 35,
  "pm10": 48
}
```

- `ts` là Unix timestamp (giây) lấy từ NTP, do ESP32 sinh ra để chính xác hơn timestamp lúc backend nhận
- Các giá trị float làm tròn 1 chữ số thập phân để giảm payload size

### 7.4. QoS, LWT, Retained

- **QoS 1** cho data (at-least-once, có thể trùng nhưng backend dedupe theo `ts`)
- **LWT** trên topic status: nếu ESP32 mất kết nối đột ngột, broker tự đẩy `"offline"` → dashboard biết trạm chết
- **Retained** trên status: client mới connect đều biết trạng thái hiện tại của trạm

## 8. Backend Python

### 8.1. Cấu trúc thư mục

```
backend/
├── main.py              # FastAPI app entry, mount routers
├── config.py            # Đọc .env: MQTT_HOST, INFLUX_TOKEN, INFLUX_ORG, INFLUX_BUCKET...
├── mqtt_client.py       # paho-mqtt subscriber, on_message → save DB + emit WS
├── db.py                # InfluxDB client wrapper, write/query helpers
├── ws_manager.py        # Quản lý danh sách WebSocket clients đang connect
├── routers/
│   ├── current.py       # GET /api/current → giá trị mới nhất
│   ├── history.py       # GET /api/history?from=...&to=... → timeseries
│   ├── stats.py         # GET /api/aqi → tính AQI từ PM2.5/PM10
│   └── ws.py            # /ws → WebSocket realtime
├── services/
│   ├── aqi.py           # Công thức AQI theo US EPA
│   ├── heat_index.py    # Heat Index từ temp + humid
│   └── alert.py         # Check ngưỡng, gửi Telegram (nếu làm)
├── requirements.txt
└── .env                 # Không commit lên git
```

### 8.2. requirements.txt

```
fastapi
uvicorn[standard]
paho-mqtt
influxdb-client
python-dotenv
httpx                 # cho Telegram bot, optional
```

### 8.3. Luồng dữ liệu

1. `mqtt_client.py` chạy trong background task khi FastAPI startup
2. Subscribe topic `weather/+/data` (wildcard `+` để hỗ trợ nhiều trạm sau này)
3. Mỗi khi nhận message: parse JSON → validate → ghi InfluxDB → gọi `ws_manager.broadcast()`
4. Tất cả WebSocket clients đang connect nhận được data realtime
5. Routes REST query InfluxDB cho biểu đồ lịch sử

### 8.4. REST API endpoints (đã triển khai)

| Method | Path | Mô tả |
|---|---|---|
| GET | `/api/current` | Giá trị mới nhất của trạm |
| GET | `/api/history?from=&to=&field=` | Timeseries trong khoảng thời gian |
| GET | `/api/stats/aqi` | AQI hiện tại + mức |
| GET | `/api/stats/heat_index` | Heat Index hiện tại |
| GET | `/api/stations` | Danh sách trạm + trạng thái online/offline |
| WS | `/ws` | WebSocket realtime |

## 9. Database InfluxDB

### 9.1. Setup

- Cài InfluxDB 2.x (binary từ influxdata.com hoặc Docker)
- Web UI ở `http://localhost:8086`
- Tạo organization, bucket, và API token khi setup lần đầu
- Lưu token vào `.env` của backend


### 9.2. Schema

Một measurement duy nhất: `weather`

| Tag | Mục đích |
|---|---|
| `station_id` | Phân biệt nhiều trạm |

| Field | Kiểu | Đơn vị |
|---|---|---|
| `temp` | float | °C |
| `humid` | float | %RH |
| `noise` | float | dB |
| `lux` | float | lux |
| `press` | float | hPa |
| `co2` | float | ppm |
| `pm25` | float | µg/m³ |
| `pm10` | float | µg/m³ |

Timestamp dùng `ts` từ payload ESP32 (đã đồng bộ NTP).

### 9.3. Retention policy

Bucket retention 30 ngày là đủ cho đồ án. Nếu cần dài hơn thì tạo bucket riêng cho data đã downsample (1 mẫu/giờ thay vì 1 mẫu/30s).

## 10. Frontend React (đã triển khai)

### 10.1. Cấu trúc trang

- **Trang chủ**: dashboard hiển thị 8 ô số realtime + AQI badge + status online/offline
- **Trang lịch sử**: chọn khoảng thời gian, vẽ biểu đồ line cho từng thông số
- **Trang cảnh báo** (tùy chọn): cấu hình ngưỡng và xem log cảnh báo

### 10.2. Thư viện gợi ý

- `react` + `vite` cho dev nhanh
- `recharts` hoặc `apexcharts` cho biểu đồ
- `socket.io-client` hoặc native WebSocket API
- `axios` cho REST calls
- `tailwindcss` cho style nhanh

## 11. Tính năng nâng cao (điểm cộng cho đồ án)

### 11.1. AQI (Air Quality Index)

Tính theo chuẩn US EPA từ PM2.5 và PM10. Output gồm:
- Giá trị AQI (0–500)
- Mức cảnh báo (Tốt / Trung bình / Không tốt cho nhóm nhạy cảm / Có hại / Rất có hại / Nguy hiểm)
- Khuyến cáo hoạt động ngoài trời

### 11.2. Heat Index

Chỉ số nhiệt cảm nhận, tính từ nhiệt độ + độ ẩm. Cảnh báo nguy cơ sốc nhiệt khi > 40°C cảm nhận.

### 11.3. Cảnh báo bão sớm

Áp suất giảm > 3 hPa trong 3 giờ → cảnh báo có khả năng có bão hoặc thời tiết xấu.

### 11.4. Bot Telegram cảnh báo

Khi vượt ngưỡng (PM2.5 > 100, CO₂ > 1000ppm, mất kết nối...) → gửi tin nhắn Telegram. Setup khá đơn giản (~100 dòng), nhưng ấn tượng khi demo.

## 12. Thứ tự triển khai

Đi theo thứ tự này để mỗi bước có chỗ test:

1. **Setup môi trường**
   - Cài Mosquitto, InfluxDB
   - Test gửi message bằng `mosquitto_pub` / `mosquitto_sub`
   - Test ghi/đọc InfluxDB qua Web UI

2. **Firmware ESP32**
   - Test đọc Modbus với Insight Sensor / Modbus Poll trước
   - Code firmware: WiFi → MQTT → loop đọc + publish
   - Test bằng MQTT Explorer xem có data đẩy lên không

3. **Backend Python**
   - Subscriber MQTT → InfluxDB
   - REST endpoints `/api/current`, `/api/history`
   - WebSocket `/ws`
   - Test bằng Postman + browser console

4. **Frontend React**
   - Layout dashboard cơ bản
   - Connect WebSocket realtime
   - Vẽ biểu đồ lịch sử
   - Tính AQI, Heat Index hiển thị

5. **Tính năng nâng cao** (nếu còn thời gian)
   - Telegram bot
   - Cảnh báo bão
   - OTA update cho ESP32

## 13. Lưu ý quan trọng

- **GND chung** giữa ESP32, MAX485, ODR-01 — không bao giờ quên.
- **Thời gian warm-up** PM sensor: 30–60s sau khi cấp nguồn, đo trong khoảng này không chính xác. Code firmware nên skip 60s đầu sau boot.
- **Cùng mạng WiFi**: laptop và ESP32 phải cùng LAN. WiFi trường có "AP isolation" sẽ làm MQTT không thông — dùng WiFi nhà hoặc hotspot điện thoại.
- **Mosquitto chỉ chạy khi laptop bật** — lưu ý lúc demo, hoặc move sau lên Raspberry Pi/VPS.
- **Không hardcode credentials** trong code — dùng `.env` cho backend, `WiFiManager` hoặc preprocessor define cho firmware.
- **Timestamp**: dùng `ts` do ESP32 sinh ra (sau NTP sync), không dùng thời điểm backend nhận message — sai lệch khi mất mạng tạm thời.
- **Dedupe**: backend nên check `ts` trước khi insert InfluxDB để tránh trùng (do QoS 1 có thể gửi duplicate).
- **Không commit `.env`, `passwd`, `*.token`** vào git.

## 14. Trạng thái triển khai (cập nhật 2026-05-08)

### 14.1. Đã hoàn thành

**Infrastructure**
- Docker Compose: Mosquitto 2 + InfluxDB 2.7, khởi động bằng `docker-compose up -d`
- `start.ps1` — khởi động cả 4 dịch vụ cùng lúc (Docker, backend, frontend, simulator)

**Backend Python** (`backend/`)

| File | Vai trò | Trạng thái |
|---|---|---|
| `main.py` | FastAPI app, lifespan startup MQTT | ✅ |
| `config.py` | Đọc biến từ `.env` | ✅ |
| `mqtt_client.py` | paho-mqtt subscriber, dedupe theo `ts`, broadcast WS | ✅ |
| `db.py` | InfluxDB write + Flux query, `WritePrecision.S` | ✅ |
| `ws_manager.py` | Broadcast WebSocket, tự dọn client chết | ✅ |
| `routers/current.py` | `GET /api/current` | ✅ |
| `routers/history.py` | `GET /api/history?start&stop&field` | ✅ |
| `routers/stats.py` | `GET /api/stats/aqi`, `heat_index`, `alerts`, `/api/stations` | ✅ |
| `routers/ws.py` | `WebSocket /ws` | ✅ |
| `services/aqi.py` | AQI US EPA, 6 mức, từ PM2.5 + PM10 | ✅ |
| `services/heat_index.py` | Heat Index Rothfusz, 5 mức cảnh báo | ✅ |
| `services/alert.py` | Kiểm ngưỡng 6 thông số (warn / danger) | ✅ |

Thư viện thực tế dùng: `fastapi`, `uvicorn[standard]`, `paho-mqtt`, `influxdb-client`, `python-dotenv`

**Frontend React** (`frontend/`)

| Thành phần | Chi tiết | Trạng thái |
|---|---|---|
| Vite 5 + React 18 | Build tool, `"type": "module"` trong package.json | ✅ |
| TailwindCSS 3 | Styling, dark theme | ✅ |
| Recharts 2 | Biểu đồ line history | ✅ |
| Axios | REST calls | ✅ |
| React Router DOM 6 | Routing Dashboard / History | ✅ |
| date-fns 3 | Format timestamp trên biểu đồ | ✅ |
| `useWebSocket.js` | Native WS, auto-reconnect 3s, chống zombie sau unmount | ✅ |
| `Dashboard.jsx` | 8 SensorCard, AqiBadge, HeatIndex panel, alert panel, StatusBadge | ✅ |
| `History.jsx` | Chọn range 1h/6h/24h/7 ngày, toggle từng field, LineChart | ✅ |

Proxy Vite: `/api` → `http://localhost:8000`, `/ws` → `ws://localhost:8000`

**Simulator** (`simulator/esp32_simulator.py`)
- Publish MQTT mỗi N giây (mặc định 30s), chu kỳ ngày/đêm theo `--interval` thực tế
- Flag `--drift`: áp suất giảm dần, PM2.5/PM10/CO₂ tăng dần
- LWT `"offline"` khi tắt bằng Ctrl+C

### 14.2. Chưa làm (tính năng nâng cao)

| Tính năng | Ghi chú |
|---|---|
| Firmware ESP32 thật | C++ Arduino, đọc Modbus ODR-01, publish MQTT |
| Bot Telegram cảnh báo | Gửi tin khi vượt ngưỡng hoặc mất kết nối |
| Cảnh báo bão sớm | Áp suất giảm > 3 hPa / 3 giờ → cảnh báo |
| OTA update ESP32 | Cập nhật firmware qua WiFi |

---

## 15. Câu lệnh hữu ích khi dev

```bash
# Mosquitto - subscribe để xem data đang đẩy lên broker
mosquitto_sub -h localhost -p 1883 -u <user> -P <pass> -t "weather/+/data" -v

# Mosquitto - publish thử để test backend khi chưa có firmware
mosquitto_pub -h localhost -p 1883 -u <user> -P <pass> \
  -t "weather/station01/data" \
  -m '{"ts":1730000000,"temp":28.5,"humid":75,"noise":52,"lux":12000,"press":1013,"co2":420,"pm25":35,"pm10":48}'

# Backend Python
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Lấy IP local của laptop
ipconfig          # Windows
ifconfig          # Linux/Mac (cũ)
ip a              # Linux (mới)
```
