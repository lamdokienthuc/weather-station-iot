import { useState, useEffect } from 'react'
import axios from 'axios'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts'
import { format } from 'date-fns'

const FIELDS = [
  { key: 'temp',  label: 'Nhiệt độ (°C)',    color: '#f97316' },
  { key: 'humid', label: 'Độ ẩm (%RH)',       color: '#3b82f6' },
  { key: 'noise', label: 'Tiếng ồn (dB)',     color: '#a855f7' },
  { key: 'lux',   label: 'Độ sáng (lux)',     color: '#eab308' },
  { key: 'press', label: 'Áp suất (hPa)',     color: '#06b6d4' },
  { key: 'co2',   label: 'CO₂ (ppm)',         color: '#22c55e' },
  { key: 'pm25',  label: 'PM2.5 (µg/m³)',     color: '#ef4444' },
  { key: 'pm10',  label: 'PM10 (µg/m³)',      color: '#ec4899' },
]

const RANGES = [
  { label: '1 giờ',  value: '-1h'  },
  { label: '6 giờ',  value: '-6h'  },
  { label: '24 giờ', value: '-24h' },
  { label: '7 ngày', value: '-168h' },
]

function formatTick(ts) {
  return format(new Date(ts * 1000), 'HH:mm')
}

export default function History() {
  const [range, setRange] = useState('-1h')
  const [selectedFields, setSelectedFields] = useState(['temp', 'humid'])
  const [chartData, setChartData] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    axios.get('/api/history', { params: { start: range } })
      .then((r) => setChartData(r.data.data ?? []))
      .catch(() => setChartData([]))
      .finally(() => setLoading(false))
  }, [range])

  const toggleField = (key) => {
    setSelectedFields((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    )
  }

  return (
    <main className="p-6 max-w-6xl mx-auto">
      <h1 className="text-2xl font-bold mb-2">Lịch sử đo</h1>

      {/* Range selector */}
      <div className="flex gap-2 mb-4 flex-wrap">
        {RANGES.map((r) => (
          <button
            key={r.value}
            onClick={() => setRange(r.value)}
            className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
              range === r.value ? 'bg-blue-600 text-white' : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
            }`}
          >
            {r.label}
          </button>
        ))}
      </div>

      {/* Field selector */}
      <div className="flex gap-2 mb-6 flex-wrap">
        {FIELDS.map((f) => (
          <button
            key={f.key}
            onClick={() => toggleField(f.key)}
            className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
              selectedFields.includes(f.key)
                ? 'text-white border-transparent'
                : 'bg-transparent text-gray-400 border-gray-600 hover:border-gray-400'
            }`}
            style={selectedFields.includes(f.key) ? { backgroundColor: f.color, borderColor: f.color } : {}}
          >
            {f.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="text-gray-400 py-20 text-center">Đang tải dữ liệu...</div>
      ) : chartData.length === 0 ? (
        <div className="text-gray-500 py-20 text-center">Chưa có dữ liệu trong khoảng thời gian này.</div>
      ) : (
        <div className="bg-gray-900 rounded-xl p-4 border border-gray-700">
          <ResponsiveContainer width="100%" height={400}>
            <LineChart data={chartData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="ts" tickFormatter={formatTick} stroke="#6b7280" tick={{ fontSize: 11 }} />
              <YAxis stroke="#6b7280" tick={{ fontSize: 11 }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: '8px' }}
                labelFormatter={(ts) => format(new Date(ts * 1000), 'dd/MM/yyyy HH:mm:ss')}
              />
              <Legend />
              {FIELDS.filter((f) => selectedFields.includes(f.key)).map((f) => (
                <Line
                  key={f.key}
                  type="monotone"
                  dataKey={f.key}
                  name={f.label}
                  stroke={f.color}
                  dot={false}
                  strokeWidth={2}
                  connectNulls
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </main>
  )
}
