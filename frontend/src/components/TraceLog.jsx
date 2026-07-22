import React, { useEffect, useRef } from 'react'
import { Terminal, Wifi } from 'lucide-react'

// ── Keyword → color map ───────────────────────────────────────────────────────
const KW_COLORS = [
  [['ONSET', '⚠', 'CRITICAL'],                'text-red-400 font-bold'],
  [['DEMO', 'SCENARIO', 'TRIGGERED'],          'text-amber-300 font-bold'],
  [['vector', 'Memory', 'precedent', 'match'], 'text-indigo-400'],
  [['Compliance', 'citations', 'regulatory'],  'text-amber-400'],
  [['Response', 'assembling', 'alert'],        'text-rose-400'],
  [['ONLINE', 'loaded', 'ready', 'RESET'],     'text-emerald-400 font-semibold'],
  [['Correlation', 'risk score'],              'text-sky-400'],
  [['Ingesting', 'SCADA'],                     'text-zinc-400'],
  [['warning', 'safe'],                        'text-zinc-400'],
]

function lineClass(line) {
  for (const [kws, cls] of KW_COLORS) {
    if (kws.some(kw => line.includes(kw))) return cls
  }
  return 'text-zinc-500'
}

/**
 * TraceLog
 * Props:
 *   lines: string[]  — rolling array from useTraceLog()
 */
export default function TraceLog({ lines = [] }) {
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [lines])

  return (
    <div className="panel flex flex-col h-full overflow-hidden" style={{ background: '#06080b' }}>
      {/* Header */}
      <div className="flex items-center gap-2.5 px-4 py-2 border-b border-zinc-800 flex-shrink-0">
        <Terminal size={12} className="text-indigo-400" />
        <span className="text-xs font-mono tracking-widest uppercase text-zinc-500">
          Backend Processing Trace
        </span>
        <div className="ml-auto flex items-center gap-2">
          <span className="text-xs font-mono text-zinc-600">{lines.length} lines</span>
          <span className="flex items-center gap-1.5">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
            <span className="text-xs font-mono text-emerald-500">LIVE</span>
          </span>
        </div>
      </div>

      {/* Log body */}
      <div
        className="flex-1 overflow-y-auto px-4 py-2 space-y-px"
        style={{ minHeight: 0, fontFamily: "'JetBrains Mono', 'Fira Code', monospace" }}
      >
        {lines.length === 0 && (
          <p className="text-zinc-700 italic text-xs py-1">Waiting for backend stream…</p>
        )}
        {lines.map((line, i) => (
          <div
            key={i}
            className={`log-entry text-xs leading-5 ${lineClass(line)}`}
          >
            <span className="text-zinc-700 mr-2 select-none">›</span>
            {line}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
