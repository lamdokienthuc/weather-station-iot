import { useEffect, useRef, useCallback } from 'react'

export function useWebSocket(url, onMessage) {
  const wsRef = useRef(null)
  const onMessageRef = useRef(onMessage)
  const deadRef = useRef(false)
  onMessageRef.current = onMessage

  const connect = useCallback(() => {
    if (deadRef.current) return
    const ws = new WebSocket(url)
    wsRef.current = ws

    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        onMessageRef.current(data)
      } catch {}
    }

    ws.onclose = () => {
      if (!deadRef.current) setTimeout(connect, 3000)
    }

    ws.onerror = () => ws.close()
  }, [url])

  useEffect(() => {
    deadRef.current = false
    connect()
    return () => {
      deadRef.current = true
      wsRef.current?.close()
    }
  }, [connect])
}
