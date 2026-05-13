export default function SensorCard({ label, value, unit, icon, color = 'blue', alert }) {
  const colorMap = {
    blue:   'border-blue-500 bg-blue-950',
    green:  'border-green-500 bg-green-950',
    yellow: 'border-yellow-500 bg-yellow-950',
    orange: 'border-orange-500 bg-orange-950',
    red:    'border-red-500 bg-red-950',
    purple: 'border-purple-500 bg-purple-950',
    cyan:   'border-cyan-500 bg-cyan-950',
    pink:   'border-pink-500 bg-pink-950',
  }
  const borderBg = colorMap[color] ?? colorMap.blue
  const alertBorder = alert === 'danger' ? 'border-red-400 animate-pulse'
                    : alert === 'warn'   ? 'border-yellow-400'
                    : ''

  return (
    <div className={`rounded-xl border-2 p-4 flex flex-col gap-1 ${borderBg} ${alertBorder}`}>
      <div className="flex items-center gap-2 text-gray-400 text-sm">
        <span>{icon}</span>
        <span>{label}</span>
        {alert && (
          <span className={`ml-auto text-xs font-bold px-2 py-0.5 rounded-full ${
            alert === 'danger' ? 'bg-red-500 text-white' : 'bg-yellow-500 text-black'
          }`}>
            {alert === 'danger' ? 'NGUY HIỂM' : 'CẢNH BÁO'}
          </span>
        )}
      </div>
      <div className="text-3xl font-bold text-white">
        {value !== undefined && value !== null ? value : '—'}
        <span className="text-base font-normal text-gray-400 ml-1">{unit}</span>
      </div>
    </div>
  )
}
