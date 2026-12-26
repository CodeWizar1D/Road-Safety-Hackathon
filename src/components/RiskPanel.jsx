const LEVEL = {
  low: { text: 'SAFE', cls: 'text-emerald-300 bg-emerald-500/15 border-emerald-500/40', bar: 'bg-emerald-400' },
  medium: { text: 'WATCH', cls: 'text-amber-300 bg-amber-500/15 border-amber-500/40', bar: 'bg-amber-400' },
  high: { text: 'HIGH RISK', cls: 'text-red-300 bg-red-500/15 border-red-500/40', bar: 'bg-red-500' },
}

export default function RiskPanel({ snap }) {
  const lv = LEVEL[snap.level]
  return (
    <section className="card p-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold">Collision risk</h2>
        <span className={`rounded-full border px-2.5 py-0.5 text-xs font-bold ${lv.cls}`}>{lv.text}</span>
      </div>

      <div className="mt-3 flex items-end gap-4">
        <div>
          <p className="text-5xl font-bold tabular-nums">{snap.score}</p>
          <p className="text-xs text-slate-400">risk score / 100</p>
        </div>
        <div className="ml-auto text-right">
          <p className="text-2xl font-semibold tabular-nums">
            {snap.minTtc === null ? '--' : snap.minTtc.toFixed(1)}
            <span className="text-sm text-slate-400"> s</span>
          </p>
          <p className="text-xs text-slate-400">lowest Time-to-Collision</p>
        </div>
      </div>

      <div className="mt-3 h-2.5 rounded-full bg-slate-800 overflow-hidden">
        <div className={`h-full transition-all duration-200 ${lv.bar}`} style={{ width: `${Math.max(3, snap.score)}%` }} />
      </div>

      <div className="mt-4 space-y-2">
        <p className="text-xs uppercase tracking-wide text-slate-500">Predicted conflicts</p>
        {snap.conflicts.length === 0 && <p className="text-sm text-slate-500">No dangerous interactions predicted.</p>}
        {snap.conflicts.map((c) => (
          <div key={c.key} className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-sm">
            <div>
              <p className="font-medium">{c.pair}</p>
              <p className="text-xs text-slate-400">{c.where}</p>
            </div>
            <span className={`font-mono font-bold ${c.level === 'high' ? 'text-red-400' : 'text-amber-300'}`}>
              {c.ttc.toFixed(1)}s
            </span>
          </div>
        ))}
      </div>
    </section>
  )
}
