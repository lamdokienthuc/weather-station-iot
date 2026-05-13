// ML insights panel: Anomaly detection + Rain prediction

const ANOMALY_COLORS = {
  normal:   { bar: 'bg-green-500',  text: 'text-green-300',  label: 'Bình thường' },
  warning:  { bar: 'bg-yellow-500', text: 'text-yellow-300', label: 'Cảnh báo'   },
  critical: { bar: 'bg-red-500',    text: 'text-red-300',    label: 'Bất thường'  },
}

const RAIN_COLORS = {
  'Thấp':      'text-green-300',
  'Trung bình':'text-yellow-300',
  'Cao':       'text-blue-300',
}

function AnomalyBar({ score, label }) {
  const pct = score != null ? Math.round(score * 100) : null
  const colors = ANOMALY_COLORS[label] ?? ANOMALY_COLORS.normal

  return (
    <div>
      <div className="flex justify-between items-center mb-1">
        <span className="text-gray-400 text-xs">Điểm bất thường</span>
        {pct != null
          ? <span className={`text-sm font-bold ${colors.text}`}>{pct}% — {colors.label}</span>
          : <span className="text-gray-500 text-xs">Chưa có model</span>}
      </div>
      <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
        {pct != null && (
          <div
            className={`h-full rounded-full transition-all duration-500 ${colors.bar}`}
            style={{ width: `${pct}%` }}
          />
        )}
      </div>
    </div>
  )
}

function RainBadge({ probability, level, advice }) {
  const pct = probability != null ? Math.round(probability * 100) : null
  const textColor = RAIN_COLORS[level] ?? 'text-gray-300'

  return (
    <div>
      <div className="flex justify-between items-center mb-1">
        <span className="text-gray-400 text-xs">Khả năng mưa (1–2h tới)</span>
        {pct != null
          ? <span className={`text-sm font-bold ${textColor}`}>{pct}% — {level}</span>
          : <span className="text-gray-500 text-xs">Chưa có model</span>}
      </div>
      <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
        {pct != null && (
          <div
            className="h-full rounded-full transition-all duration-500 bg-blue-500"
            style={{ width: `${pct}%` }}
          />
        )}
      </div>
      {advice && pct >= 35 && (
        <p className={`text-xs mt-1 ${textColor}`}>{advice}</p>
      )}
    </div>
  )
}

export default function MlPanel({ anomaly, rain }) {
  const hasAnyData = anomaly || rain
  const anomalyNotTrained = !anomaly || anomaly.status === 'not_trained'
  const rainNotTrained    = !rain    || rain.status    === 'not_trained'
  const bothNotTrained    = anomalyNotTrained && rainNotTrained

  return (
    <div className="rounded-xl border border-indigo-700 bg-indigo-950 p-4">
      <div className="flex items-center gap-2 mb-3">
        <span className="text-indigo-300 font-semibold">ML Insights</span>
        {bothNotTrained && (
          <span className="text-xs text-gray-500 bg-gray-800 px-2 py-0.5 rounded-full">
            Chưa train — chạy notebooks để có model
          </span>
        )}
      </div>

      <div className="space-y-4">
        <AnomalyBar
          score={anomaly?.anomaly_score}
          label={anomaly?.label}
        />
        <RainBadge
          probability={rain?.probability}
          level={rain?.level}
          advice={rain?.advice}
        />
      </div>

      {bothNotTrained && (
        <p className="text-gray-600 text-xs mt-3">
          Chạy lần lượt: <code className="text-gray-500">01_data_collection → 02_anomaly_detection → 04_rain_prediction</code>
        </p>
      )}
    </div>
  )
}
