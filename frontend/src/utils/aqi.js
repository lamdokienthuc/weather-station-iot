export function aqiColor(aqi) {
  if (aqi === null || aqi === undefined) return '#6b7280'
  if (aqi <= 50)  return '#22c55e'
  if (aqi <= 100) return '#eab308'
  if (aqi <= 150) return '#f97316'
  if (aqi <= 200) return '#ef4444'
  if (aqi <= 300) return '#a855f7'
  return '#7f1d1d'
}

export function aqiLabel(aqi) {
  if (aqi === null || aqi === undefined) return 'N/A'
  if (aqi <= 50)  return 'Tốt'
  if (aqi <= 100) return 'Trung bình'
  if (aqi <= 150) return 'Không tốt'
  if (aqi <= 200) return 'Có hại'
  if (aqi <= 300) return 'Rất có hại'
  return 'Nguy hiểm'
}
