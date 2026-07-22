import React, { useState, useCallback } from 'react'
import { Play, RotateCcw, Zap, CheckCircle2 } from 'lucide-react'
import { runScenario, resetScenario } from '../hooks/useApi'

const SCENARIO_DURATION_MS = 130_000   // 130 s — slightly longer than the 120 s scenario

/**
 * DemoControl — run / reset buttons for the vizag_pattern demo.
 */
export default function DemoControl() {
  const [running,    setRunning]    = useState(false)
  const [resetting,  setResetting]  = useState(false)
  const [statusMsg,  setStatusMsg]  = useState('')
  const [succeeded,  setSucceeded]  = useState(false)

  const handleRun = useCallback(async () => {
    if (running) return
    setRunning(true)
    setSucceeded(false)
    setStatusMsg('Injecting vizag_pattern…')
    try {
      const res = await runScenario('vizag_pattern')
      setStatusMsg(res.message ?? 'Scenario active — watch ZONE_4')
      setSucceeded(true)
    } catch {
      setStatusMsg('Backend unreachable')
      setRunning(false)
      return
    }
    // Auto-re-enable after scenario duration
    setTimeout(() => {
      setRunning(false)
      setSucceeded(false)
      setStatusMsg('')
    }, SCENARIO_DURATION_MS)
  }, [running])

  const handleReset = useCallback(async () => {
    if (resetting) return
    setResetting(true)
    setStatusMsg('Resetting zones…')
    try {
      await resetScenario()
      setStatusMsg('Zones reset to baseline')
      setRunning(false)
      setSucceeded(false)
    } catch {
      setStatusMsg('Reset failed')
    }
    setTimeout(() => { setResetting(false); setStatusMsg('') }, 3000)
  }, [resetting])

  return (
    <div className="flex items-center gap-2.5">
      {/* Status message */}
      {statusMsg && (
        <span className="text-xs font-mono text-zinc-400 max-w-[180px] text-right leading-tight hidden sm:block">
          {statusMsg}
        </span>
      )}

      {/* Reset button */}
      <button
        id="btn-reset"
        onClick={handleReset}
        disabled={resetting || running}
        title="Reset all zones to baseline"
        className="
          flex items-center gap-1.5 px-3 py-2 rounded border
          border-zinc-700 text-zinc-500
          hover:border-zinc-500 hover:text-zinc-300
          disabled:opacity-30 disabled:cursor-not-allowed
          transition-all duration-200 text-xs font-mono
        "
      >
        <RotateCcw size={11} className={resetting ? 'animate-spin' : ''} />
        Reset
      </button>

      {/* Primary CTA */}
      <button
        id="btn-run-demo"
        onClick={handleRun}
        disabled={running}
        title="Run Vizag pattern scenario on ZONE_4"
        className={`
          flex items-center gap-2 px-5 py-2 rounded border
          font-mono font-bold text-sm transition-all duration-300
          disabled:cursor-not-allowed select-none
          ${running
            ? 'border-amber-500/60 bg-amber-950/40 text-amber-400 animate-pulse'
            : 'border-indigo-500 bg-indigo-500/15 text-indigo-300 hover:bg-indigo-500/30 hover:text-white hover:shadow-lg hover:shadow-indigo-500/20 active:scale-95'
          }
        `}
      >
        {running
          ? <><Zap size={13} className="animate-bounce" /> Running…</>
          : succeeded
            ? <><CheckCircle2 size={13} className="text-emerald-400" /> Done</>
            : <><Play size={13} /> Run Demo</>
        }
      </button>
    </div>
  )
}
