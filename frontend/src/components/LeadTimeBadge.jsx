import React from 'react'
import { Clock, AlertTriangle, ShieldAlert } from 'lucide-react'

/**
 * LeadTimeBadge
 * Props:
 *   leadTimeMinutes: number  — advance warning time from alert object
 *   criticalZones:   number  — number of zones in critical state
 */
export default function LeadTimeBadge({ leadTimeMinutes = 0, criticalZones = 0 }) {
  const active = criticalZones > 0

  return (
    <div className={`
      relative flex flex-col items-center justify-center
      px-6 py-2.5 rounded-lg border transition-all duration-700
      ${active
        ? 'border-red-500/60 bg-red-950/30'
        : 'border-zinc-800 bg-zinc-900/40'
      }
    `}>
      {/* Outer animated ring when critical */}
      {active && (
        <span className="absolute inset-0 rounded-lg border border-red-500/30 animate-ping opacity-20 pointer-events-none" />
      )}

      {/* Label row */}
      <div className="flex items-center gap-1.5 mb-0.5">
        {active
          ? <AlertTriangle size={11} className="text-red-400" />
          : <Clock         size={11} className="text-zinc-600" />
        }
        <span className={`text-xs font-mono uppercase tracking-[0.15em] ${active ? 'text-red-400' : 'text-zinc-600'}`}>
          {active ? 'Advance Warning' : 'No Active Alert'}
        </span>
      </div>

      {/* Big time value */}
      <div className={`
        text-4xl font-mono font-black leading-none
        ${active ? 'text-red-400 lead-badge-active' : 'text-zinc-700'}
      `}>
        {active && leadTimeMinutes > 0 ? leadTimeMinutes.toFixed(1) : active ? '< 0.1' : '--'}
      </div>

      {/* Sub-label */}
      <div className={`text-xs font-mono mt-0.5 ${active ? 'text-red-400/60' : 'text-zinc-700'}`}>
        minutes
      </div>

      {/* Zone count */}
      {active && (
        <div className="flex items-center gap-1.5 mt-1">
          <ShieldAlert size={10} className="text-red-400" />
          <span className="text-xs font-mono font-bold text-red-300 tracking-widest">
            {criticalZones} ZONE{criticalZones > 1 ? 'S' : ''} CRITICAL
          </span>
        </div>
      )}
    </div>
  )
}
