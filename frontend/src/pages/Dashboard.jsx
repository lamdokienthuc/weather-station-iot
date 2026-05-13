import { useState, useEffect, useCallback } from 'react'
import axios from 'axios'
import { useWebSocket } from '../hooks/useWebSocket'
import SensorCard from '../components/SensorCard'
import AqiBadge from '../components/AqiBadge'
import StatusBadge from '../components/StatusBadge'
import MlPanel from '../components/MlPanel'

const WS_URL = `ws://${window.location.host}/ws`

const SENSORS = [
  { key: 'temp',  label: 'Nhiệt độ',   unit: '°C',     icon: '🌡️', color: 'orange' },
  { key: 'humid', label: 'Độ ẩm',      unit: '%RH',    icon: '💧', color: 'blue'   },
  { key: 'noise', label: 'Tiếng ồn',   unit: 'dB',     icon: '🔊', color: 'purple' },
  { key: 'lux',   label: 'Độ sáng',    unit: 'lux',    icon: '☀️', color: 'yellow' },
  { key: 'press', label: 'Áp suất',    unit: 'hPa',    icon: '🌬️', color: 'cyan'   },
  { key: 'co2',   label: 'CO₂',        unit: 'ppm',    icon: '🏭', color: 'green'  },
  { key: 'pm25',  label: 'PM2.5',      unit: 'µg/m³',  icon: '🌫️', color: 'red'    },
  { key: 'pm10',  label: 'PM10',       unit: 'µg/m³',  icon: '🌫️', color: 'pink'   },
]

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [aqi, setAqi] = useState(null)
  const [heatIdx, setHeatIdx] = useState(null)
  const [alerts, setAlerts] = useState([])
  const [status, setStatus] = useState('unknown')
  const [mlData, setMlData] = useState({ anomaly: null, rain: null })

  const fetchStats = useCallback(async () => {
    try {
      const [aqiRes, hiRes, alertRes] = await Promise.all([
        axios.get('/api/stats/aqi'),
        axios.get('/api/stats/heat_index'),
        axios.get('/api/stats/alerts'),
      ])
      setAqi(aqiRes.data)
      setHeatIdx(hiRes.data)
      setAlerts(alertRes.data.alerts ?? [])
    } catch {}
  }, [])

  const fetchMl = useCallback(async () => {
    const [anomalyRes, rainRes] = await Promise.all([
      axios.get('/api/ml/anomaly').catch(() => null),
      axios.get('/api/ml/rain').catch(() => null),
    ])
    setMlData({ anomaly: anomalyRes?.data, rain: rainRes?.data })
  }, [])

  useEffect(() => {
    axios.get('/api/current').then((r) => setData(r.data)).catch(() => {})
    axios.get('/api/stations').then((r) => {
      const s = r.data.stations?.[0]
      if (s) setStatus(s.status)
    }).catch(() => {})
    fetchStats()
    fetchMl()
  }, [fetchStats, fetchMl])

  useWebSocket(WS_URL, (msg) => {
    if (msg.type === 'data') {
      setData(msg)
      setStatus('online')
      fetchStats()
      fetchMl()
    }
    if (msg.type === 'status') {
      setStatus(msg.status)
    }
  })

  const alertMap = Object.fromEntries(alerts.map((a) => [a.field, a.severity]))

  return (
    <main className="p-6 max-w-6xl mx-auto">
      <div className="flex items-center justify-between mb-6 flex-wrap gap-3">
        <div>
          <h1 className="text-2xl font-bold">Dashboard Realtime</h1>
          <p className="text-gray-400 text-sm">Trạm station01 — cập nhật mỗi 30 giây</p>
        </div>
        <StatusBadge status={status} lastTs={data?.ts} />
      </div>

      {/* AQI + Heat Index + ML Panel */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        <AqiBadge aqi={aqi?.aqi} level={aqi?.level} advice={aqi?.advice} />
        <div className="rounded-xl border-2 border-orange-500 bg-orange-950 p-4">
          <div className="text-gray-400 text-sm mb-1">Heat Index (Cảm nhận nhiệt)</div>
          <div className="flex items-end gap-3">
            <div className="text-5xl font-bold text-orange-300">
              {heatIdx?.heat_index ?? '—'}
              <span className="text-base font-normal text-gray-400 ml-1">°C</span>
            </div>
            <div className="mb-1">
              <div className="font-semibold text-lg text-orange-300">{heatIdx?.level ?? ''}</div>
              <div className="text-gray-400 text-xs max-w-xs">{heatIdx?.advice}</div>
            </div>
          </div>
        </div>
      </div>

      {/* ML Panel */}
      <MlPanel anomaly={mlData.anomaly} rain={mlData.rain} />

      {/* 8 sensor cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
        {SENSORS.map(({ key, label, unit, icon, color }) => (
          <SensorCard
            key={key}
            label={label}
            unit={unit}
            icon={icon}
            color={color}
            value={data?.[key]}
            alert={alertMap[key]}
          />
        ))}
      </div>

      {alerts.length > 0 && (
        <div className="mt-6 rounded-xl border border-red-700 bg-red-950 p-4">
          <h2 className="font-bold text-red-300 mb-2">Cảnh báo ngưỡng</h2>
          <ul className="space-y-1">
            {alerts.map((a) => (
              <li key={a.field} className={`text-sm ${a.severity === 'danger' ? 'text-red-300' : 'text-yellow-300'}`}>
                {a.severity === 'danger' ? '🚨' : '⚠️'} {a.label}: {a.value} {a.unit}
              </li>
            ))}
          </ul>
        </div>
      )}
    </main>
  )
}
