import React, { useState, useCallback } from 'react'
import { Play, RotateCcw, Cpu, Wifi, WifiOff } from 'lucide-react'
import { runScenario, resetScenario } from '../hooks/useApi'

export default function Header({ backendOk, leadTimeMinutes, criticalZones }) {
  const [running, setRunning] = useState(false)
  const [resetting, setResetting] = useState(false)
  const [msg, setMsg] = useState('')

  const handleRun = useCallback(async () => {
    setRunning(true)
    setMsg('Triggering scenario…')
    try {
      const res = await runScenario('vizag_pattern', 'ZONE_4')
      setMsg(res.message || 'Scenario active')
    } catch {
      setMsg('Backend error — is the server running?')
    }
    setTimeout(() => { setMsg(''); setRunning(false) }, 4000)
  }, [])

  const handleReset = useCallback(async () => {
    setResetting(true)
    setMsg('Resetting all zones…')
    try {
      await resetScenario()
      setMsg('All zones reset to baseline.')
    } catch {
      setMsg('Reset failed.')
    }
    setTimeout(() => { setMsg(''); setResetting(false) }, 3000)
  }, [])

  const hasCritical = criticalZones > 0

  return (
    <header className="flex items-center justify-between px-6 py-3 border-b border-bg-border bg-bg-panel">
      {/* Brand */}
      <div className="flex items-center gap-3">
        <div className="p-1.5 rounded bg-accent/20 border border-accent/30">
          <Cpu size={18} className="text-accent" />
        </div>
        <div>
          <h1 className="text-sm font-bold text-text-primary tracking-wider">Industrial Memory Intelligence</h1>
          <p className="text-xs text-text-muted font-mono">AI-Powered Compound Risk Detection Platform</p>
        </div>
      </div>

      {/* Centre: lead time badge */}
      <div className={`flex flex-col items-center px-6 py-1.5 rounded border transition-all duration-500
        ${hasCritical ? 'border-crit/60 bg-crit/10 lead-badge-active' : 'border-bg-border bg-bg/40'}`}>
        <div className="text-xs font-mono text-text-muted uppercase tracking-widest">Advance Warning</div>
        <div className={`text-3xl font-mono font-bold ${hasCritical ? 'text-crit' : 'text-text-muted'}`}>
          {hasCritical ? `${leadTimeMinutes.toFixed(1)}` : '--'}
        </div>
        <div className="text-xs font-mono text-text-secondary">minutes lead time</div>
      </div>

      {/* Right: controls + status */}
      <div className="flex items-center gap-3">
        {/* Backend status */}
        <div className={`flex items-center gap-1.5 text-xs font-mono px-2 py-1 rounded border
          ${backendOk ? 'border-safe/40 text-safe' : 'border-crit/40 text-crit'}`}>
          {backendOk ? <Wifi size={11} /> : <WifiOff size={11} />}
          {backendOk ? 'ONLINE' : 'OFFLINE'}
        </div>

        {/* Alert count */}
        {hasCritical && (
          <div className="flex items-center gap-1.5 text-xs font-mono px-2.5 py-1 rounded border border-crit/50 bg-crit/10 text-crit animate-pulse">
            ⚠ {criticalZones} CRITICAL
          </div>
        )}

        {/* Reset */}
        <button
          id="btn-reset-scenario"
          onClick={handleReset}
          disabled={resetting}
          className="flex items-center gap-2 px-3 py-2 rounded border border-bg-border text-text-secondary hover:border-accent/40 hover:text-accent transition-all duration-200 text-xs font-mono disabled:opacity-50"
        >
          <RotateCcw size={13} className={resetting ? 'animate-spin' : ''} />
          Reset
        </button>

        {/* RUN DEMO — THE BIG BUTTON */}
        <button
          id="btn-run-demo"
          onClick={handleRun}
          disabled={running}
          className={`flex items-center gap-2 px-5 py-2.5 rounded border font-mono font-bold text-sm transition-all duration-300
            ${running
              ? 'border-warn/60 bg-warn/15 text-warn animate-pulse'
              : 'border-accent bg-accent/20 text-accent hover:bg-accent hover:text-white hover:shadow-lg hover:shadow-accent/30'
            }`}
        >
          <Play size={15} className={running ? 'animate-bounce' : ''} />
          {running ? 'Running…' : 'Run Demo Scenario'}
        </button>

        {msg && (
          <span className="text-xs font-mono text-text-secondary max-w-32 text-right">{msg}</span>
        )}
      </div>
    </header>
  )
}
