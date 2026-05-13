import { aqiColor, aqiLabel } from '../utils/aqi'

export default function AqiBadge({ aqi, level, advice }) {
  const color = aqiColor(aqi)
  return (
    <div className="rounded-xl border-2 p-4 bg-gray-900" style={{ borderColor: color }}>
      <div className="text-gray-400 text-sm mb-1">AQI (Chất lượng không khí)</div>
      <div className="flex items-end gap-3">
        <div className="text-5xl font-bold" style={{ color }}>
          {aqi ?? '—'}
        </div>
        <div className="mb-1">
          <div className="font-semibold text-lg" style={{ color }}>
            {level ?? aqiLabel(aqi)}
          </div>
          <div className="text-gray-400 text-xs max-w-xs">{advice}</div>
        </div>
      </div>
    </div>
  )
}
