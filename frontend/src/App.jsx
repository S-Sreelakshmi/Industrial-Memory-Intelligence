import React, { useState, useMemo } from 'react'
import { Cpu, Wifi, WifiOff, Activity } from 'lucide-react'

import { useZones }     from './hooks/useZones'
import { useTraceLog }  from './hooks/useTraceLog'
import { useZoneAlert } from './hooks/useApi'

import PlantHeatmap     from './components/PlantHeatmap'
import ValidationMatrix from './components/ValidationMatrix'
import MemoryCard       from './components/MemoryCard'
import LeadTimeBadge    from './components/LeadTimeBadge'
import TraceLog         from './components/TraceLog'
import DemoControl      from './components/DemoControl'

// ─────────────────────────────────────────────────────────────────────────────

export default function App() {
  const [selectedZone, setSelectedZone] = useState('ZONE_4')

  // ── Data ──────────────────────────────────────────────────────────────────
  const { zones, error, lastUpdated } = useZones()
  const traceLines                    = useTraceLog()

  const selectedZoneData = zones.find(z => z.zone_id === selectedZone)
  const criticalZones    = zones.filter(z => z.status === 'critical')
  const hasCritical      = criticalZones.length > 0

  // Alert polling — only when the selected zone is critical
  const isSelectedCritical = selectedZoneData?.status === 'critical'
  const { alert } = useZoneAlert(selectedZone, isSelectedCritical)

  // Lead time: max across all critical zones (from cached zone data)
  const maxLeadTime = useMemo(() => {
    const vals = zones.filter(z => z.lead_time_minutes > 0).map(z => z.lead_time_minutes)
    return vals.length ? Math.max(...vals) : 0
  }, [zones])

  const showMemoryCard = isSelectedCritical && !!alert?.matched_incident
  const backendOk      = !error

  // ── Layout ────────────────────────────────────────────────────────────────
  return (
    <div
      className="flex flex-col bg-zinc-950 text-zinc-100"
      style={{ height: '100vh', overflow: 'hidden', fontFamily: "'Inter', system-ui, sans-serif" }}
    >

      {/* ════ TOPBAR ════════════════════════════════════════════════════════ */}
      <header className="flex-shrink-0 flex items-center justify-between
                         px-5 py-2.5 border-b border-zinc-800 bg-zinc-950/95 z-20
                         backdrop-blur-sm">

        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="p-1.5 rounded bg-indigo-500/15 border border-indigo-500/30">
            <Cpu size={16} className="text-indigo-400" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-zinc-100 tracking-wider leading-none">
              Industrial Memory Intelligence
            </h1>
            <p className="text-xs text-zinc-600 font-mono mt-0.5">
              AI-Powered Compound Risk Detection Platform
            </p>
          </div>
        </div>

        {/* Centre: lead-time badge */}
        <LeadTimeBadge leadTimeMinutes={maxLeadTime} criticalZones={criticalZones.length} />

        {/* Right: status indicators + demo controls */}
        <div className="flex items-center gap-3">
          {/* Backend health */}
          <div className={`flex items-center gap-1.5 text-xs font-mono px-2.5 py-1.5 rounded border
            ${backendOk
              ? 'border-emerald-800 text-emerald-500 bg-emerald-950/30'
              : 'border-red-800 text-red-400 bg-red-950/30 animate-pulse'
            }`}>
            {backendOk ? <Wifi size={11} /> : <WifiOff size={11} />}
            {backendOk ? 'ONLINE' : 'OFFLINE'}
          </div>

          {/* Critical alert count */}
          {hasCritical && (
            <div className="flex items-center gap-1.5 text-xs font-mono px-2.5 py-1.5
                            rounded border border-red-700/60 bg-red-950/30 text-red-400 animate-pulse">
              <Activity size={11} />
              {criticalZones.length} CRITICAL
            </div>
          )}

          {/* Timestamp */}
          {lastUpdated && (
            <span className="text-xs font-mono text-zinc-700 hidden lg:block">
              {lastUpdated.toLocaleTimeString()}
            </span>
          )}

          <DemoControl />
        </div>
      </header>

      {/* ════ MAIN GRID ══════════════════════════════════════════════════════
          Layout:
            [Row 1] Heatmap (left)  | Validation Matrix (right)
            [Row 2] Memory Card+Zone Detail (left) | Zone Metrics (right)
            [Row 3] Trace Log (full width, fixed height)
      ══════════════════════════════════════════════════════════════════════ */}
      <div
        className="flex-1 grid gap-2.5 p-2.5 overflow-hidden"
        style={{
          gridTemplateRows:    '1fr 1fr 140px',
          gridTemplateColumns: '1fr 1fr',
          minHeight: 0,
        }}
      >
        {/* [1,1] Plant Heatmap */}
        <div style={{ gridColumn: 1, gridRow: 1, minHeight: 0 }}>
          <PlantHeatmap
            zones={zones}
            selectedZone={selectedZone}
            onSelectZone={setSelectedZone}
          />
        </div>

        {/* [1,2] Validation Matrix */}
        <div style={{ gridColumn: 2, gridRow: 1, minHeight: 0 }}>
          <ValidationMatrix zone={selectedZoneData} />
        </div>

        {/* [2,1] Memory Card or placeholder */}
        <div style={{ gridColumn: 1, gridRow: 2, minHeight: 0 }}>
          <MemoryCard alert={showMemoryCard ? alert : null} />
        </div>

        {/* [2,2] Zone Detail Panel */}
        <div style={{ gridColumn: 2, gridRow: 2, minHeight: 0 }}>
          <ZoneDetailPanel zone={selectedZoneData} alert={isSelectedCritical ? alert : null} />
        </div>

        {/* [3, 1–2] Trace Log — full width */}
        <div style={{ gridColumn: '1 / -1', gridRow: 3, minHeight: 0 }}>
          <TraceLog lines={traceLines} />
        </div>
      </div>
    </div>
  )
}

// ─── Zone Detail Panel ────────────────────────────────────────────────────────

function Metric({ label, value, colorClass = 'text-zinc-200', large }) {
  return (
    <div>
      <div className="text-zinc-600 text-xs font-mono mb-0.5">{label}</div>
      <div className={`font-bold font-mono ${large ? 'text-2xl' : 'text-base'} ${colorClass}`}>{value}</div>
    </div>
  )
}

function ZoneDetailPanel({ zone, alert }) {
  if (!zone) {
    return (
      <div className="panel h-full flex items-center justify-center">
        <p className="text-zinc-700 text-xs font-mono">Select a zone on the heatmap</p>
      </div>
    )
  }

  const statusColor =
    zone.status === 'critical' ? 'text-red-400 border-red-700/60' :
    zone.status === 'warning'  ? 'text-amber-400 border-amber-700/60' :
                                  'text-emerald-400 border-emerald-800/60'

  const ppmClass =
    (zone.gas_ppm ?? 0) > 800 ? 'text-red-400' :
    (zone.gas_ppm ?? 0) > 400 ? 'text-amber-400' : 'text-emerald-400'

  const rateClass =
    (zone.gas_rate_of_change ?? 0) > 20 ? 'text-red-400' :
    (zone.gas_rate_of_change ?? 0) > 5  ? 'text-amber-400' : 'text-zinc-300'

  return (
    <div className="panel h-full flex flex-col overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-800 flex-shrink-0">
        <h2 className="text-xs font-mono font-bold tracking-[0.2em] uppercase text-zinc-300">
          Zone Detail
        </h2>
        <span className={`font-mono text-xs font-bold border px-2 py-0.5 rounded ${statusColor}`}>
          {zone.zone_id} · {zone.status?.toUpperCase()}
        </span>
      </div>

      {/* Metrics */}
      <div className="flex-1 overflow-y-auto px-4 py-3 space-y-3" style={{ minHeight: 0 }}>
        <div className="grid grid-cols-2 gap-x-6 gap-y-3 text-xs font-mono">
          <Metric label="Gas PPM"    value={zone.gas_ppm?.toFixed(0) ?? '--'}  colorClass={ppmClass} large />
          <Metric label="Rate Δ/min" value={`${zone.gas_rate_of_change > 0 ? '+' : ''}${zone.gas_rate_of_change?.toFixed(1) ?? '--'}`} colorClass={rateClass} large />
          <Metric label="XGB Score"  value={alert?.xgb_score   != null ? `${alert.xgb_score.toFixed(0)}/100`  : '--'} />
          <Metric label="Drift Score" value={alert?.drift_score != null ? `${alert.drift_score.toFixed(0)}/100` : '--'} />
        </div>

        {/* Permit row */}
        <div>
          <div className="text-zinc-600 text-xs font-mono uppercase tracking-widest mb-1.5">Active Permit</div>
          <div className="flex items-center gap-2 flex-wrap">
            <span className={`px-2 py-0.5 rounded border font-mono text-xs
              ${zone.permit_active
                ? 'border-amber-700/50 bg-amber-900/20 text-amber-400'
                : 'border-zinc-800 text-zinc-600'
              }`}>
              {zone.permit_type?.replace(/_/g, ' ') || 'none'}
            </span>
            {zone.permit_active && zone.permit_distance_m && (
              <span className="text-zinc-600 font-mono text-xs">{zone.permit_distance_m}m from sensor</span>
            )}
          </div>
        </div>

        {/* Contributing factors */}
        <div>
          <div className="text-zinc-600 text-xs font-mono uppercase tracking-widest mb-1.5">Contributing Factors</div>
          <div className="flex flex-wrap gap-1.5">
            {(zone.contributing_factors ?? []).map((f, i) => (
              <span key={i}
                className="text-xs font-mono px-2 py-0.5 rounded bg-indigo-900/20 border border-indigo-700/30 text-indigo-400">
                {f.replace(/_/g, ' ')}
              </span>
            ))}
            {!zone.contributing_factors?.length && (
              <span className="text-zinc-700 text-xs font-mono">nominal</span>
            )}
          </div>
        </div>

        {/* Lead time (from alert) */}
        {alert?.lead_time_minutes > 0 && (
          <div className="flex items-center justify-between px-3 py-2 rounded border border-red-800/40 bg-red-950/20">
            <span className="text-xs font-mono text-zinc-500 uppercase tracking-widest">Lead Time</span>
            <span className="text-base font-mono font-black text-red-400">
              {alert.lead_time_minutes.toFixed(1)} min
            </span>
          </div>
        )}
      </div>
    </div>
  )
}
