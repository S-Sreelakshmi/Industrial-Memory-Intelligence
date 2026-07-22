import React from 'react'
import { AlertTriangle, Shield, Brain } from 'lucide-react'

// ── Legacy system: single-metric gas threshold only ───────────────────────────
const LEGACY_ALARM_PPM = 1200

function legacyAssess(zone) {
  if (!zone) return { status: 'safe', score: 2, label: 'SAFE', reason: 'Awaiting sensor data…' }
  const ppm = zone.gas_ppm ?? 0
  if (ppm > LEGACY_ALARM_PPM)
    return { status: 'critical', score: 94, label: 'CRITICAL', reason: `Gas ${ppm.toFixed(0)} ppm — static threshold exceeded` }
  if (ppm > 800)
    return { status: 'warning',  score: 52, label: 'WARNING',  reason: `Gas ${ppm.toFixed(0)} ppm — approaching limit` }
  return { status: 'safe', score: Math.min(Math.round(ppm / 12), 45), label: 'SAFE',
           reason: `Gas ${ppm.toFixed(0)} ppm — below ${LEGACY_ALARM_PPM} ppm threshold` }
}

// ── Shared sub-components ─────────────────────────────────────────────────────

const STATUS_STYLE = {
  safe:     { ring: 'border-emerald-500/60', text: 'text-emerald-400', bar: '#10b981', bg: 'bg-emerald-500/10', dot: 'bg-emerald-500' },
  warning:  { ring: 'border-amber-500/60',   text: 'text-amber-400',   bar: '#f59e0b', bg: 'bg-amber-500/10',   dot: 'bg-amber-500' },
  critical: { ring: 'border-red-500/60',     text: 'text-red-400',     bar: '#ef4444', bg: 'bg-red-500/10',     dot: 'bg-red-500 animate-pulse' },
}

function ScoreBar({ score, status }) {
  const color = STATUS_STYLE[status]?.bar ?? '#10b981'
  return (
    <div className="w-full bg-zinc-800 rounded-full h-1.5 mt-1 overflow-hidden">
      <div
        className="h-1.5 rounded-full transition-all duration-700"
        style={{ width: `${Math.min(score, 100)}%`, background: color, boxShadow: `0 0 6px ${color}88` }}
      />
    </div>
  )
}

function Panel({ title, tagline, icon: Icon, iconClass, status, score, reason, factors, isLegacy }) {
  const s = STATUS_STYLE[status] ?? STATUS_STYLE.safe

  return (
    <div className={`
      flex-1 flex flex-col rounded-lg border-2 p-4 transition-all duration-700 relative overflow-hidden
      ${s.ring}
      ${status === 'critical' ? 'shadow-crit-glow' : status === 'warning' ? 'shadow-warn-glow' : ''}
    `} style={{ background: 'rgba(9,11,15,0.8)' }}>

      {/* Top label */}
      <div className="flex items-start justify-between mb-3 gap-2">
        <div className="flex items-center gap-2">
          <div className={`p-1.5 rounded border ${s.ring} ${s.bg} flex-shrink-0`}>
            <Icon size={13} className={iconClass} />
          </div>
          <div>
            <div className={`text-xs font-mono tracking-widest uppercase font-bold ${isLegacy ? 'text-zinc-500' : 'text-indigo-400'}`}>
              {isLegacy ? '⚠ Legacy System' : '✦ Memory Engine'}
            </div>
            <div className="text-xs text-zinc-400 font-semibold mt-0.5">{title}</div>
          </div>
        </div>

        {/* Status pill */}
        <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded border text-xs font-mono font-bold ${s.ring} ${s.bg} ${s.text} flex-shrink-0`}>
          <span className={`w-1.5 h-1.5 rounded-full ${s.dot}`} />
          {status.toUpperCase()}
        </div>
      </div>

      {/* Big score */}
      <div className="mb-3">
        <div className="flex items-end gap-1.5">
          <span className={`text-5xl font-mono font-black leading-none ${s.text}`}>
            {score.toFixed(0)}
          </span>
          <span className="text-zinc-500 font-mono text-sm mb-1">/100</span>
        </div>
        <ScoreBar score={score} status={status} />
      </div>

      {/* Reason */}
      <div className="text-xs font-mono text-zinc-400 bg-zinc-900 border border-zinc-800 rounded px-3 py-2 mb-3 leading-relaxed">
        {reason}
      </div>

      {/* IME compound factors */}
      {!isLegacy && factors?.length > 0 && (
        <div className="flex-1">
          <div className="text-xs font-mono text-zinc-500 uppercase tracking-widest mb-1.5">Compound factors</div>
          <div className="flex flex-wrap gap-1.5">
            {factors.map((f, i) => (
              <span key={i} className={`text-xs font-mono px-2 py-0.5 rounded border ${s.ring} ${s.bg} ${s.text}`}>
                {f.replace(/_/g, ' ')}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Legacy blind spots */}
      {isLegacy && (
        <div className="mt-auto flex items-start gap-2 text-xs font-mono text-zinc-500 border border-zinc-800 rounded px-3 py-2 bg-zinc-900/60">
          <AlertTriangle size={11} className="mt-0.5 flex-shrink-0 text-amber-500" />
          <span className="leading-relaxed">
            Monitors instantaneous gas ppm only. Blind to permit proximity, shift changes, maintenance overlap, and drift.
          </span>
        </div>
      )}
    </div>
  )
}

// ── Main component ────────────────────────────────────────────────────────────
export default function ValidationMatrix({ zone }) {
  const legacy = legacyAssess(zone)
  const ime = zone
    ? { status: zone.status ?? 'safe', score: zone.risk_score ?? 0,
        reason: `Compound assessment — ${zone.contributing_factors?.length ?? 0} correlated risk factor(s)`,
        factors: zone.contributing_factors ?? [] }
    : { status: 'safe', score: 0, reason: 'Select a zone on the heatmap', factors: [] }

  const detectionGap = zone && legacy.status === 'safe' && ime.status !== 'safe'

  return (
    <div className="panel h-full flex flex-col">
      {/* Header */}
      <div className="px-4 py-3 border-b border-zinc-800">
        <h2 className="text-xs font-mono font-bold tracking-[0.2em] uppercase text-zinc-300">
          Validation Matrix
        </h2>
        <p className="text-xs text-zinc-500 font-mono mt-0.5">
          {zone
            ? `${zone.zone_id} · ${zone.gas_ppm?.toFixed(0) ?? '--'} ppm · permit: ${zone.permit_type ?? 'none'}`
            : 'Side-by-side system comparison — select a zone'}
        </p>
      </div>

      {/* Panels */}
      <div className="flex gap-3 flex-1 p-4 min-h-0 overflow-hidden">
        <Panel
          isLegacy
          icon={Shield}
          iconClass="text-zinc-500"
          title="Legacy Threshold System"
          tagline="single-point alarm"
          status={legacy.status}
          score={legacy.score}
          reason={legacy.reason}
          factors={[]}
        />

        {/* VS divider */}
        <div className="flex flex-col items-center justify-center gap-2 px-0.5">
          <div className="w-px flex-1 bg-zinc-800" />
          <span className="text-zinc-500 font-mono text-xs font-bold bg-zinc-900 border border-zinc-800 rounded px-1.5 py-1">
            VS
          </span>
          <div className="w-px flex-1 bg-zinc-800" />
        </div>

        <Panel
          isLegacy={false}
          icon={Brain}
          iconClass="text-indigo-400"
          title="Industrial Memory Engine"
          tagline="XGBoost · LSTM · Vector RAG"
          status={ime.status}
          score={ime.score}
          reason={ime.reason}
          factors={ime.factors}
        />
      </div>

      {/* Detection gap callout */}
      {detectionGap && (
        <div className="mx-4 mb-4 flex items-center gap-3 px-4 py-2.5 rounded border border-red-500/50 bg-red-500/8 animate-fade-in">
          <AlertTriangle size={15} className="text-red-400 flex-shrink-0" />
          <p className="text-xs font-mono text-red-400 leading-relaxed">
            <strong>DETECTION GAP:</strong> Legacy shows SAFE — IME shows {ime.status.toUpperCase()}.
            Compound risk is invisible to threshold-only monitoring.
          </p>
        </div>
      )}
    </div>
  )
}
