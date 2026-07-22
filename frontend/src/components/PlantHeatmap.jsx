import React from 'react'

// ── Zone layout geometry (SVG viewBox 900 × 460) ─────────────────────────────
const ZONE_LAYOUT = [
  { id: 'ZONE_1', label: ['Coke Oven', 'Battery A'],  cx: 110, cy:  95, rx: 78, ry: 46 },
  { id: 'ZONE_2', label: ['Pump',      'House'],       cx: 290, cy:  85, rx: 60, ry: 40 },
  { id: 'ZONE_3', label: ['Tank',      'Farm'],        cx: 490, cy:  75, rx: 70, ry: 44 },
  { id: 'ZONE_4', label: ['Coke Oven', 'Battery B'],   cx: 110, cy: 255, rx: 78, ry: 46 },
  { id: 'ZONE_5', label: ['Compressor','House'],       cx: 290, cy: 255, rx: 62, ry: 42 },
  { id: 'ZONE_6', label: ['Process',   'Unit'],        cx: 490, cy: 255, rx: 68, ry: 44 },
  { id: 'ZONE_7', label: ['LNG',       'Storage'],     cx: 690, cy: 165, rx: 62, ry: 42 },
  { id: 'ZONE_8', label: ['Utility',   'Area'],        cx: 690, cy: 355, rx: 64, ry: 42 },
]

const PIPES = [
  [110, 141, 110, 209], [188, 95, 230, 87], [350, 83, 420, 77],
  [188, 255, 228, 255], [352, 255, 422, 255], [558, 255, 628, 210],
  [558, 79, 628, 125],  [690, 207, 690, 313], [110, 301, 290, 301],
  [490, 119, 490, 211],
]

const STATUS = {
  safe:     { fill: 'rgba(16,185,129,0.08)',  stroke: '#10b981', text: '#10b981', glow: '#10b98133' },
  warning:  { fill: 'rgba(245,158,11,0.10)', stroke: '#f59e0b', text: '#f59e0b', glow: '#f59e0b44' },
  critical: { fill: 'rgba(239,68,68,0.13)',  stroke: '#ef4444', text: '#ef4444', glow: '#ef444466' },
}

function ZoneNode({ def, data, isSelected, onClick }) {
  const status  = data?.status ?? 'safe'
  const colors  = STATUS[status]
  const score   = data?.risk_score ?? 0
  const ppm     = data?.gas_ppm    ?? 0

  return (
    <g
      id={`zone-node-${def.id}`}
      className="cursor-pointer"
      onClick={() => onClick(def.id)}
      style={{ transition: 'filter 0.5s' }}
      filter={status !== 'safe' ? `drop-shadow(0 0 8px ${colors.glow})` : undefined}
    >
      {/* Outer pulse ring — only when critical */}
      {status === 'critical' && (
        <ellipse
          cx={def.cx} cy={def.cy}
          rx={def.rx + 10} ry={def.ry + 10}
          fill="none"
          stroke="#ef4444"
          strokeWidth="1.5"
          opacity="0.25"
          style={{
            transformOrigin: `${def.cx}px ${def.cy}px`,
            animation: 'critPulse 1.6s ease-in-out infinite',
          }}
        />
      )}

      {/* Warning soft halo */}
      {status === 'warning' && (
        <ellipse
          cx={def.cx} cy={def.cy}
          rx={def.rx + 7} ry={def.ry + 7}
          fill="none" stroke="#f59e0b" strokeWidth="1" opacity="0.2"
          style={{ transformOrigin: `${def.cx}px ${def.cy}px`, animation: 'warnPulse 2.5s ease-in-out infinite' }}
        />
      )}

      {/* Main zone body */}
      <ellipse
        cx={def.cx} cy={def.cy}
        rx={def.rx} ry={def.ry}
        fill={colors.fill}
        stroke={colors.stroke}
        strokeWidth={isSelected ? 2.5 : 1.5}
        style={{ transition: 'all 0.6s ease' }}
      />

      {/* Selection highlight ring */}
      {isSelected && (
        <ellipse
          cx={def.cx} cy={def.cy}
          rx={def.rx + 4} ry={def.ry + 4}
          fill="none" stroke="#6366f1" strokeWidth="2" opacity="0.7"
          strokeDasharray="6 3"
        />
      )}

      {/* Zone label lines */}
      {def.label.map((ln, i) => (
        <text key={i}
          x={def.cx} y={def.cy - 10 + i * 14}
          textAnchor="middle"
          fill={colors.text}
          fontSize="10" fontFamily="Inter, sans-serif" fontWeight="600"
          letterSpacing="0.3"
        >{ln}</text>
      ))}

      {/* Risk % */}
      <text
        x={def.cx} y={def.cy + 20}
        textAnchor="middle"
        fill={colors.text}
        fontSize="13" fontFamily="'JetBrains Mono', monospace" fontWeight="700"
        opacity="0.95"
      >{score.toFixed(0)}%</text>

      {/* PPM */}
      <text
        x={def.cx} y={def.cy + 34}
        textAnchor="middle"
        fill="#64748b"
        fontSize="9" fontFamily="'JetBrains Mono', monospace"
      >{ppm.toFixed(0)} ppm</text>
    </g>
  )
}

export default function PlantHeatmap({ zones = [], selectedZone, onSelectZone }) {
  const zoneMap = Object.fromEntries(zones.map(z => [z.zone_id, z]))

  const nSafe  = zones.filter(z => z.status === 'safe').length
  const nWarn  = zones.filter(z => z.status === 'warning').length
  const nCrit  = zones.filter(z => z.status === 'critical').length

  return (
    <div className="panel h-full flex flex-col">
      {/* ── Header ── */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-800">
        <div>
          <h2 className="text-xs font-mono font-bold tracking-[0.2em] uppercase text-zinc-300">
            Plant Floor Schematic
          </h2>
          <p className="text-xs text-zinc-500 font-mono mt-0.5">Live Zone Risk Monitor · {zones.length} zones</p>
        </div>
        <div className="flex gap-3 text-xs font-mono">
          <span className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-emerald-500" />
            <span className="text-zinc-400">{nSafe} safe</span>
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-amber-500" />
            <span className="text-amber-400">{nWarn} warn</span>
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-red-500" style={{ animation: 'critPulse 1.4s infinite' }} />
            <span className={`font-bold ${nCrit > 0 ? 'text-red-400' : 'text-zinc-500'}`}>{nCrit} crit</span>
          </span>
        </div>
      </div>

      {/* ── SVG canvas ── */}
      <div className="flex-1 relative overflow-hidden scanlines" style={{ background: '#080a0d', minHeight: 0 }}>
        <svg
          viewBox="0 0 800 420"
          className="w-full h-full"
          style={{ fontFamily: 'Inter, sans-serif' }}
        >
          <defs>
            <pattern id="hm-grid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#0f172a" strokeWidth="0.7" />
            </pattern>
            <style>{`
              @keyframes critPulse { 0%,100%{opacity:0.2;transform:scale(1)} 50%{opacity:0.5;transform:scale(1.08)} }
              @keyframes warnPulse { 0%,100%{opacity:0.15} 50%{opacity:0.35} }
            `}</style>
          </defs>
          <rect width="800" height="420" fill="url(#hm-grid)" />

          {/* Pipes — dark layer */}
          {PIPES.map((p, i) => (
            <line key={`pd-${i}`} x1={p[0]} y1={p[1]} x2={p[2]} y2={p[3]}
              stroke="#0f172a" strokeWidth="7" strokeLinecap="round" />
          ))}
          {/* Pipes — accent layer */}
          {PIPES.map((p, i) => (
            <line key={`pa-${i}`} x1={p[0]} y1={p[1]} x2={p[2]} y2={p[3]}
              stroke="#1e3a5f" strokeWidth="2" strokeLinecap="round" opacity="0.6" />
          ))}

          {/* Watermark */}
          <text x="400" y="408" textAnchor="middle"
            fill="#1e293b" fontSize="10"
            fontFamily="'JetBrains Mono', monospace" letterSpacing="5">
            INDUSTRIAL COMPLEX · ZONE MONITORING ACTIVE
          </text>

          {/* Zone nodes */}
          {ZONE_LAYOUT.map(def => (
            <ZoneNode key={def.id}
              def={def}
              data={zoneMap[def.id]}
              isSelected={selectedZone === def.id}
              onClick={onSelectZone}
            />
          ))}
        </svg>

        <div className="absolute bottom-2 right-3 text-xs text-zinc-600 font-mono">
          ↙ click zone to inspect
        </div>
      </div>
    </div>
  )
}
