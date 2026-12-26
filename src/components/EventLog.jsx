const STATUS = {
  Mitigating: 'text-amber-300 bg-amber-500/15 border-amber-500/40',
  Resolved: 'text-emerald-300 bg-emerald-500/15 border-emerald-500/40',
}

export default function EventLog({ snap }) {
  return (
    <section className="card p-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold">Dangerous-interaction log</h2>
        <span className="text-xs text-slate-400">{snap.events.length} recorded this session</span>
      </div>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wide text-slate-500">
              <th className="py-2 pr-4 font-medium">Time</th>
              <th className="py-2 pr-4 font-medium">Interaction</th>
              <th className="py-2 pr-4 font-medium">Location</th>
              <th className="py-2 pr-4 font-medium">Approach</th>
              <th className="py-2 pr-4 font-medium">TTC</th>
              <th className="py-2 pr-4 font-medium">Actions taken</th>
              <th className="py-2 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {snap.events.length === 0 && (
              <tr><td colSpan="7" className="py-6 text-center text-slate-500">No events yet. Press "Simulate conflict" to try one.</td></tr>
            )}
            {snap.events.slice(0, 8).map((e) => (
              <tr key={e.id} className="border-t border-slate-800/80">
                <td className="py-2 pr-4 font-mono text-xs text-slate-400">{e.ts.toLocaleTimeString()}</td>
                <td className="py-2 pr-4 font-medium">{e.pair}</td>
                <td className="py-2 pr-4 text-slate-300">{e.location}</td>
                <td className="py-2 pr-4 text-slate-300">{e.approach}</td>
                <td className="py-2 pr-4 font-mono text-red-300">{e.ttc.toFixed(1)}s</td>
                <td className="py-2 pr-4 text-slate-400">Simulated warning + phase illustration{e.outcome ? ` · ${e.outcome}` : ''}</td>
                <td className="py-2">
                  <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${STATUS[e.status]}`}>{e.status}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
