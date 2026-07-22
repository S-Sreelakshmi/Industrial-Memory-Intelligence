import { useCallback, useEffect, useRef, useState } from 'react'

const API = 'http://localhost:8000'

/**
 * Polls GET /zones/{zoneId}/alert every 3 s.
 * Only fires when `isCritical` is true.
 */
export function useZoneAlert(zoneId, isCritical = false) {
  const [alert,   setAlert]   = useState(null)
  const [loading, setLoading] = useState(false)
  const cancelRef = useRef(false)

  const fetchAlert = useCallback(async () => {
    if (!zoneId || !isCritical) { setAlert(null); return }
    setLoading(true)
    try {
      const r = await fetch(`${API}/zones/${zoneId}/alert`)
      if (!cancelRef.current) {
        setAlert(r.ok ? await r.json() : null)
      }
    } catch {
      if (!cancelRef.current) setAlert(null)
    } finally {
      if (!cancelRef.current) setLoading(false)
    }
  }, [zoneId, isCritical])

  useEffect(() => {
    cancelRef.current = false
    fetchAlert()
    const id = setInterval(fetchAlert, 3000)
    return () => { cancelRef.current = true; clearInterval(id) }
  }, [fetchAlert])

  return { alert, loading }
}

/** POST /simulate/scenario with scenario_name */
export async function runScenario(scenarioName = 'vizag_pattern') {
  const r = await fetch(`${API}/simulate/scenario`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ scenario_name: scenarioName }),
  })
  return r.json()
}

/** POST /simulate/reset */
export async function resetScenario() {
  const r = await fetch(`${API}/simulate/reset`, { method: 'POST' })
  return r.json()
}
