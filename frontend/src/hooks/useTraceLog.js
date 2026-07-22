import { useState, useEffect, useRef } from 'react'

const API      = 'http://localhost:8000'
const MAX_LINES = 50

/**
 * Opens an EventSource to GET /trace.
 * Returns a rolling array of the last MAX_LINES log lines.
 * Auto-reconnects on error after 3 s.
 */
export function useTraceLog() {
  const [lines, setLines] = useState([])
  const esRef      = useRef(null)
  const cancelRef  = useRef(false)

  useEffect(() => {
    cancelRef.current = false

    const connect = () => {
      if (cancelRef.current) return
      const es = new EventSource(`${API}/trace`)
      esRef.current = es

      es.onmessage = (e) => {
        if (cancelRef.current) return
        try {
          const payload = JSON.parse(e.data)
          const line    = payload.line ?? payload.message ?? String(e.data)
          setLines(prev => [...prev.slice(-(MAX_LINES - 1)), line])
        } catch {
          setLines(prev => [...prev.slice(-(MAX_LINES - 1)), String(e.data)])
        }
      }

      es.onerror = () => {
        es.close()
        if (!cancelRef.current) setTimeout(connect, 3000)
      }
    }

    connect()
    return () => {
      cancelRef.current = true
      esRef.current?.close()
    }
  }, [])

  return lines
}
