import { useState, useEffect, useRef } from 'react'

const API = 'http://localhost:8000'
const POLL_INTERVAL = 2000

/**
 * Polls GET /zones every 2 seconds.
 * Returns { zones: ZoneObject[], error: string|null, lastUpdated: Date|null }
 */
export function useZones() {
  const [zones, setZones]           = useState([])
  const [error, setError]           = useState(null)
  const [lastUpdated, setLastUpdated] = useState(null)
  const cancelledRef = useRef(false)

  useEffect(() => {
    cancelledRef.current = false

    const poll = async () => {
      try {
        const r = await fetch(`${API}/zones`)
        if (cancelledRef.current) return
        if (r.ok) {
          const data = await r.json()
          setZones(data)
          setError(null)
          setLastUpdated(new Date())
        } else {
          setError(`HTTP ${r.status}`)
        }
      } catch {
        if (!cancelledRef.current) setError('Backend offline')
      }
    }

    poll()
    const id = setInterval(poll, POLL_INTERVAL)
    return () => {
      cancelledRef.current = true
      clearInterval(id)
    }
  }, [])

  return { zones, error, lastUpdated }
}
