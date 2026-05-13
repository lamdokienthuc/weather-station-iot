# ============================================================
# start.ps1 — Khởi động toàn bộ hệ thống trạm quan trắc
# ============================================================
# Yêu cầu: Docker Desktop, Python 3.11+, Node.js 18+
# Chạy: .\start.ps1
# ============================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "=== Trạm Quan Trắc Thời Tiết IoT ===" -ForegroundColor Cyan
Write-Host ""

# ── 1. Khởi động Mosquitto + InfluxDB qua Docker Compose ──────────
Write-Host "[1/4] Khởi động Mosquitto và InfluxDB..." -ForegroundColor Yellow
docker compose up -d mosquitto influxdb
if (-not $?) { Write-Host "Lỗi: Docker compose thất bại. Kiểm tra Docker Desktop." -ForegroundColor Red; exit 1 }

Write-Host "      Chờ InfluxDB sẵn sàng (15 giây)..." -ForegroundColor Gray
Start-Sleep -Seconds 15

# ── 2. Khởi động Backend Python ───────────────────────────────────
Write-Host "[2/4] Khởi động Backend FastAPI..." -ForegroundColor Yellow
Set-Location backend
if (-not (Test-Path "venv")) {
    Write-Host "      Tạo virtual environment..." -ForegroundColor Gray
    python -m venv venv
}
& .\venv\Scripts\Activate.ps1
pip install -r requirements.txt -q
Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", "cd '$PWD'; .\venv\Scripts\Activate.ps1; uvicorn main:app --reload --host 0.0.0.0 --port 8000" -WindowStyle Normal
Set-Location ..

# ── 3. Khởi động Frontend React ───────────────────────────────────
Write-Host "[3/4] Khởi động Frontend React..." -ForegroundColor Yellow
Set-Location frontend
if (-not (Test-Path "node_modules")) {
    Write-Host "      Cài npm packages..." -ForegroundColor Gray
    npm install --silent
}
Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", "cd '$PWD'; npm run dev" -WindowStyle Normal
Set-Location ..

# ── 4. Khởi động Simulator ────────────────────────────────────────
Write-Host "[4/4] Khởi động ESP32 Simulator..." -ForegroundColor Yellow
Set-Location simulator
Start-Process -FilePath "powershell" -ArgumentList "-NoExit", "-Command", "cd '$PWD'; python esp32_simulator.py --interval 5" -WindowStyle Normal
Set-Location ..

Write-Host ""
Write-Host "=== Tất cả dịch vụ đã khởi động ===" -ForegroundColor Green
Write-Host ""
Write-Host "  Dashboard:    http://localhost:3000" -ForegroundColor Cyan
Write-Host "  Backend API:  http://localhost:8000" -ForegroundColor Cyan
Write-Host "  API Docs:     http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "  InfluxDB UI:  http://localhost:8086" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Simulator gửi data mỗi 5 giây (dùng --interval 30 khi có phần cứng thật)" -ForegroundColor Gray
Write-Host ""
