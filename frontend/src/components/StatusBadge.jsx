import { formatDistanceToNow } from 'date-fns'
import { vi } from 'date-fns/locale'

export default function StatusBadge({ status, lastTs }) {
  const online = status === 'online'
  const lastSeen = lastTs ? formatDistanceToNow(new Date(lastTs * 1000), { addSuffix: true, locale: vi }) : null

  return (
    <div className="flex items-center gap-3">
      <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-medium ${
        online ? 'bg-green-900 text-green-300' : 'bg-red-900 text-red-300'
      }`}>
        <span className={`w-2 h-2 rounded-full ${online ? 'bg-green-400 animate-pulse' : 'bg-red-400'}`} />
        {online ? 'Online' : status === 'offline' ? 'Offline' : 'Chưa kết nối'}
      </span>
      {lastSeen && <span className="text-gray-500 text-xs">Cập nhật {lastSeen}</span>}
    </div>
  )
}
