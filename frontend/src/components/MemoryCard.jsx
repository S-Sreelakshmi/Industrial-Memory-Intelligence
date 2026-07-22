import React, { useState } from 'react'
import { BookOpen, AlertOctagon, ChevronDown, ChevronUp, CheckSquare, Square, Brain } from 'lucide-react'

// ── Similarity gradient bar ───────────────────────────────────────────────────
function SimilarityBar({ score }) {
  const pct = Math.round((score ?? 0) * 100)
  return (
    <div className="flex items-center gap-3">
      <div className="flex-1 bg-zinc-800 rounded-full h-2 overflow-hidden">
        <div
          className="h-2 rounded-full transition-all duration-1000"
          style={{
            width: `${pct}%`,
            background: 'linear-gradient(90deg, #6366f1, #8b5cf6, #a855f7)',
            boxShadow: '0 0 10px #6366f188',
          }}
        />
      </div>
      <span className="font-mono text-base font-black text-indigo-400 min-w-[3.5rem] text-right">
        {pct}%
      </span>
    </div>
  )
}

// ── Interactive checklist item ────────────────────────────────────────────────
function ChecklistItem({ text, index }) {
  const [done, setDone] = useState(false)
  const urgent = index === 0
  return (
    <button
      className={`
        w-full text-left flex items-start gap-2.5 px-3 py-2 rounded border text-xs font-mono
        leading-relaxed transition-all duration-200
        ${done
          ? 'border-emerald-800/40 bg-emerald-900/10 opacity-50'
          : urgent
            ? 'border-red-500/40 bg-red-900/10 hover:bg-red-900/20'
            : 'border-zinc-800 hover:border-zinc-600 hover:bg-zinc-800/50'
        }
      `}
      onClick={() => setDone(v => !v)}
    >
      {done
        ? <CheckSquare size={13} className="text-emerald-500 flex-shrink-0 mt-0.5" />
        : <Square      size={13} className={`flex-shrink-0 mt-0.5 ${urgent ? 'text-red-400' : 'text-zinc-500'}`} />
      }
      <span className={done ? 'line-through text-zinc-600' : urgent ? 'text-red-300 font-semibold' : 'text-zinc-400'}>
        {text}
      </span>
    </button>
  )
}

// ── Main component ────────────────────────────────────────────────────────────
export default function MemoryCard({ alert }) {
  const [showNarrative,  setShowNarrative]  = useState(false)
  const [showCitations,  setShowCitations]  = useState(true)

  if (!alert?.matched_incident) {
    return (
      <div className="panel h-full flex flex-col items-center justify-center p-6">
        <div className="w-12 h-12 rounded-full bg-zinc-800 border border-zinc-700 flex items-center justify-center mb-4">
          <Brain size={20} className="text-zinc-600" />
        </div>
        <p className="text-zinc-600 text-xs font-mono text-center max-w-[200px] leading-relaxed">
          Institutional memory search activates when compound risk crosses critical threshold
        </p>
      </div>
    )
  }

  const inc  = alert.matched_incident
  const name = inc.incident_name ?? inc.name ?? 'Unknown Incident'
  const sim  = inc.similarity_score ?? 0

  return (
    <div className="panel h-full flex flex-col overflow-hidden border-red-900/40 shadow-crit-glow">
      {/* ── Header ── */}
      <div className="flex items-start gap-3 px-4 py-3 border-b border-zinc-800 flex-shrink-0">
        <div className="p-2 rounded bg-red-500/10 border border-red-500/30 flex-shrink-0 mt-0.5">
          <BookOpen size={14} className="text-red-400" />
        </div>
        <div className="flex-1 min-w-0">
          <div className="text-xs font-mono text-red-400 uppercase tracking-widest font-bold mb-0.5">
            Institutional Memory Match
          </div>
          <h3 className="text-sm font-bold text-zinc-200 leading-snug line-clamp-2">{name}</h3>
          <p className="text-xs text-zinc-500 font-mono mt-0.5">
            {inc.date} · {inc.zone_type?.replace(/_/g, ' ')}
          </p>
        </div>
      </div>

      {/* ── Similarity ── */}
      <div className="px-4 pt-3 pb-2 flex-shrink-0">
        <div className="text-xs font-mono text-zinc-500 uppercase tracking-widest mb-2">Pattern Similarity</div>
        <SimilarityBar score={sim} />
        <p className="text-xs text-zinc-500 font-mono mt-1.5">
          Matched on: gas drift · {inc.feature_snapshot?.permit_type?.replace(/_/g, ' ') || 'permit'} · shift pattern
        </p>
      </div>

      {/* ── Scrollable content ── */}
      <div className="flex-1 overflow-y-auto px-4 pb-4 space-y-3" style={{ minHeight: 0 }}>

        {/* Regulatory Citations */}
        <div>
          <button
            className="w-full flex items-center justify-between text-xs font-mono uppercase tracking-widest text-amber-400 mb-2 py-1"
            onClick={() => setShowCitations(v => !v)}
          >
            <span className="flex items-center gap-2">
              <AlertOctagon size={11} />
              Regulatory Violations ({alert.regulatory_citations?.length ?? 0})
            </span>
            {showCitations ? <ChevronUp size={11} /> : <ChevronDown size={11} />}
          </button>

          {showCitations && (
            <div className="space-y-1.5">
              {(alert.regulatory_citations ?? []).map((c, i) => (
                <div key={i} className="flex items-start gap-2 p-2.5 rounded border border-amber-900/30 bg-amber-900/8">
                  <span className="text-amber-400 font-mono text-xs font-bold flex-shrink-0 mt-0.5">§</span>
                  <span className="text-xs text-zinc-400 font-mono leading-relaxed">{c}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Mitigation Checklist */}
        <div>
          <div className="text-xs font-mono text-emerald-400 uppercase tracking-widest mb-2">
            Step-by-Step Mitigation
          </div>
          <div className="space-y-1.5">
            {(alert.mitigation_checklist ?? []).map((step, i) => (
              <ChecklistItem key={i} text={step} index={i} />
            ))}
          </div>
        </div>

        {/* Causal chain (collapsible) */}
        <div>
          <button
            className="w-full flex items-center justify-between text-xs font-mono uppercase tracking-widest text-zinc-500 mb-2 py-1"
            onClick={() => setShowNarrative(v => !v)}
          >
            <span>Incident Causal Chain</span>
            {showNarrative ? <ChevronUp size={11} /> : <ChevronDown size={11} />}
          </button>
          {showNarrative && (
            <p className="text-xs text-zinc-500 leading-relaxed font-mono p-3 bg-zinc-900 border border-zinc-800 rounded">
              {inc.narrative}
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
