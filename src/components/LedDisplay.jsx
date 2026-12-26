function Board({ name, active, className }) {
  return (
    <div
      className={`rounded-lg border px-2 py-2 text-center ${className} ${
        active ? 'border-red-500 bg-red-950/60 shadow-[0_0_22px_rgba(239,68,68,0.55)]' : 'border-slate-800 bg-slate-900'
      }`}
    >
      <p className="text-[10px] uppercase tracking-widest text-slate-500">{name} approach</p>
      <div className={`mt-1 font-mono text-xs font-bold leading-tight ${active ? 'text-amber-300 led-blink' : 'text-emerald-500/60'}`}>
        {active ? (<>⚠ PEDESTRIANS<br />SLOW DOWN</>) : (<>● CLEAR</>)}
      </div>
    </div>
  )
}

export default function LedDisplay({ snap }) {
  const a = snap.alerts
  return (
    <section className="card p-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold">LED warning preview</h2>
        <span className="text-xs text-emerald-300 flex items-center gap-1.5">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" /> Browser simulation only
        </span>
      </div>

      <div className="mt-3 grid grid-cols-3 grid-rows-3 gap-2 items-center">
        <Board name="North" active={a.N} className="col-start-2 row-start-1" />
        <Board name="West" active={a.W} className="col-start-1 row-start-2" />
        <div className="col-start-2 row-start-2 grid place-items-center">
          <div className="h-9 w-9 rotate-45 rounded-md border border-slate-700 bg-slate-800" />
        </div>
        <Board name="East" active={a.E} className="col-start-3 row-start-2" />
        <Board name="South" active={a.S} className="col-start-2 row-start-3" />
      </div>

      <div className="mt-3 rounded-lg bg-black/50 border border-slate-800 p-2 font-mono text-[11px] leading-5 text-emerald-400/90 h-[110px] overflow-hidden">
        <p className="text-slate-500">$ simulated device log (not connected)</p>
        {snap.serial.length === 0 && <p className="text-slate-600">&gt; waiting for events…</p>}
        {snap.serial.slice(0, 4).map((s) => (
          <p key={s.id}>&gt; {s.text}</p>
        ))}
      </div>
    </section>
  )
}
