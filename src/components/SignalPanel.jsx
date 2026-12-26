const HEAD = { green: 'bg-emerald-400', red: 'bg-red-500' }
const STATUS = {
  pending: 'text-amber-300 bg-amber-500/15 border-amber-500/40',
  approved: 'text-emerald-300 bg-emerald-500/15 border-emerald-500/40',
  rejected: 'text-slate-300 bg-slate-500/15 border-slate-500/40',
}

export default function SignalPanel({ snap }) {
  const s = snap.signal
  return (
    <section className="card p-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold">Illustrative signal phase</h2>
        <span className="text-xs text-sky-300">In-browser model only</span>
      </div>

      <div className="mt-3 flex items-center gap-4">
        <div className="flex gap-3">
          {[['N–S', s.heads.NS], ['E–W', s.heads.EW]].map(([n, c]) => (
            <div key={n} className="text-center">
              <div className={`h-6 w-6 rounded-full mx-auto ${HEAD[c]} ${s.protect ? 'led-blink' : ''}`} />
              <p className="text-[10px] text-slate-400 mt-1">{n}</p>
            </div>
          ))}
        </div>
        <div>
          <p className={`text-sm font-medium ${s.protect ? 'text-amber-300' : ''}`}>{s.phase}</p>
          <p className="text-xs text-slate-400">{s.remaining.toFixed(0)} s remaining</p>
        </div>
      </div>

      <div className="mt-4 space-y-2">
        <p className="text-xs uppercase tracking-wide text-slate-500">Illustrative phase events</p>
        {snap.requests.length === 0 && <p className="text-sm text-slate-500">No requests yet.</p>}
        {snap.requests.slice(0, 3).map((r) => (
          <div key={r.id} className="rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-sm">
            <div className="flex items-center justify-between gap-2">
              <span className="font-medium">{r.action}</span>
              <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${STATUS[r.status]}`}>{r.status}</span>
            </div>
            <p className="text-xs text-slate-400">{r.location} · {r.note}</p>
          </div>
        ))}
        <p className="text-[11px] text-slate-500">No SUMO or public traffic-signal controller is connected. No real signal is controlled.</p>
      </div>
    </section>
  )
}
