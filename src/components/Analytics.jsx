// Demo data: replace with FastAPI endpoints (e.g. /api/hotspots) later.
const HOTSPOTS = [
  { name: 'Intersection A · North crossing', conflicts: 42, score: 88, note: 'Two-wheelers turning across crossing' },
  { name: 'Intersection A · West crossing', conflicts: 31, score: 71, note: 'Short pedestrian clearance time' },
  { name: 'Market Road junction', conflicts: 24, score: 58, note: 'Vendors narrow the crossing' },
  { name: 'School gate crossing', conflicts: 17, score: 44, note: 'Peak at school-out hours' },
  { name: 'Bus stop crossing', conflicts: 9, score: 27, note: 'Pedestrians cross behind stopped buses' },
]

const HOURS = [2, 1, 1, 1, 3, 8, 15, 26, 22, 14, 11, 13, 16, 12, 11, 15, 24, 31, 27, 18, 11, 7, 4, 3]

const TYPES = [
  { label: 'Pedestrian ↔ Car', value: 44, color: 'bg-sky-400' },
  { label: 'Pedestrian ↔ Motorcycle', value: 38, color: 'bg-fuchsia-400' },
  { label: 'Pedestrian ↔ Bus / truck', value: 12, color: 'bg-teal-400' },
  { label: 'Motorcycle ↔ Car', value: 6, color: 'bg-amber-400' },
]

const RECS = [
  { title: 'Install a raised crossing at the North arm', detail: 'Slows turning vehicles right where most conflicts occur.', impact: 'High' },
  { title: 'Lengthen pedestrian clearance on the West crossing', detail: 'Pedestrians are still on the road when green starts.', impact: 'High' },
  { title: 'Add a protected two-wheeler turning lane', detail: 'Separates riders from pedestrians at the corner.', impact: 'Medium' },
  { title: 'Move the bus stop 20 m downstream', detail: 'Removes the hidden-pedestrian blind spot.', impact: 'Medium' },
]

const IMPACT = { High: 'text-red-300 bg-red-500/15 border-red-500/40', Medium: 'text-amber-300 bg-amber-500/15 border-amber-500/40' }

export default function Analytics({ snap }) {
  const maxH = Math.max(...HOURS)
  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-sky-500/30 bg-sky-500/10 px-4 py-2 text-xs text-sky-200">Illustrative sample analytics only. These values are hard-coded demonstration data, not observations from a real road or trained AI model.</div>
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {[
          ['Conflicts (last 30 days)', '123', 'text-red-400'],
          ['Highest-risk location', 'North crossing', 'text-amber-300'],
          ['Peak risk hour', '5–6 PM', 'text-sky-300'],
          ['This session', `${snap.stats.highRisk} events`, 'text-emerald-300'],
        ].map(([l, v, c]) => (
          <div key={l} className="card p-4">
            <p className="text-xs uppercase tracking-wide text-slate-400">{l}</p>
            <p className={`mt-1 text-2xl font-bold ${c}`}>{v}</p>
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-3 gap-4">
        <section className="card p-4 lg:col-span-2">
          <h2 className="font-semibold">Conflicts by hour of day</h2>
          <div className="mt-4 flex items-end gap-1 h-44">
            {HOURS.map((h, i) => (
              <div key={i} className="flex-1 flex flex-col items-center justify-end h-full gap-1">
                <div
                  className={`w-full rounded-t ${h > maxH * 0.7 ? 'bg-red-500' : h > maxH * 0.4 ? 'bg-amber-400' : 'bg-sky-500/70'}`}
                  style={{ height: `${(h / maxH) * 100}%` }}
                  title={`${i}:00 · ${h} conflicts`}
                />
              </div>
            ))}
          </div>
          <div className="flex justify-between text-[10px] text-slate-500 mt-1 px-0.5">
            <span>12 AM</span><span>6 AM</span><span>12 PM</span><span>6 PM</span><span>11 PM</span>
          </div>
        </section>

        <section className="card p-4">
          <h2 className="font-semibold">Conflict types</h2>
          <div className="mt-4 space-y-3">
            {TYPES.map((t) => (
              <div key={t.label}>
                <div className="flex justify-between text-sm"><span>{t.label}</span><span className="text-slate-400">{t.value}%</span></div>
                <div className="mt-1 h-2 rounded-full bg-slate-800"><div className={`h-full rounded-full ${t.color}`} style={{ width: `${t.value}%` }} /></div>
              </div>
            ))}
          </div>
        </section>
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <section className="card p-4">
          <h2 className="font-semibold">Recurring high-risk locations</h2>
          <div className="mt-3 space-y-3">
            {HOTSPOTS.map((h, i) => (
              <div key={h.name} className="flex items-center gap-3">
                <span className="h-7 w-7 shrink-0 grid place-items-center rounded-full bg-slate-800 text-xs font-bold">{i + 1}</span>
                <div className="flex-1 min-w-0">
                  <div className="flex justify-between text-sm gap-2">
                    <span className="font-medium truncate">{h.name}</span>
                    <span className="text-slate-400 shrink-0">{h.conflicts} events</span>
                  </div>
                  <div className="mt-1 h-1.5 rounded-full bg-slate-800">
                    <div className={`h-full rounded-full ${h.score > 70 ? 'bg-red-500' : h.score > 40 ? 'bg-amber-400' : 'bg-emerald-400'}`} style={{ width: `${h.score}%` }} />
                  </div>
                  <p className="text-xs text-slate-500 mt-0.5">{h.note}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="card p-4">
          <h2 className="font-semibold">Recommended road-safety improvements</h2>
          <div className="mt-3 space-y-2">
            {RECS.map((r) => (
              <div key={r.title} className="rounded-lg border border-slate-800 bg-slate-900/60 p-3">
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-medium">{r.title}</p>
                  <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase shrink-0 ${IMPACT[r.impact]}`}>{r.impact} impact</span>
                </div>
                <p className="text-xs text-slate-400 mt-1">{r.detail}</p>
              </div>
            ))}
          </div>
        </section>
      </div>
      <p className="text-xs text-slate-500">Analytics shown are sample data for the prototype.</p>
    </div>
  )
}
