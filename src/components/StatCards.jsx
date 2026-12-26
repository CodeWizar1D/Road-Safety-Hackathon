export default function StatCards({ snap }) {
  const { counts, stats } = snap
  const live = counts.ped + counts.bike + counts.car + counts.bus
  const cards = [
    { label: 'Road users in simulation', value: live, sub: `${counts.ped} pedestrians · ${counts.bike} two-wheelers`, color: 'text-sky-300' },
    { label: 'High-risk scenarios', value: stats.highRisk, sub: 'Synthetic simulation events', color: 'text-red-400' },
    { label: 'Simulated LED alerts', value: stats.ledActs, sub: 'Browser preview; no ESP32 connected', color: 'text-amber-300' },
    { label: 'Simulated yield events', value: stats.prevented, sub: `${stats.pedHeld} pedestrians held · ${stats.slowed} vehicles slowed`, color: 'text-emerald-300' },
    { label: 'Simulated collision events', value: stats.collisions, sub: 'Synthetic scenario counter; not field data', color: stats.collisions ? 'text-red-400' : 'text-emerald-300' },
  ]
  return (
    <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
      {cards.map((c) => (
        <div key={c.label} className="card p-4">
          <p className="text-xs uppercase tracking-wide text-slate-400">{c.label}</p>
          <p className={`mt-1 text-3xl font-bold tabular-nums ${c.color}`}>{c.value}</p>
          <p className="text-xs text-slate-500 mt-0.5">{c.sub}</p>
        </div>
      ))}
    </div>
  )
}
