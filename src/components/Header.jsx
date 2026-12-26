const TABS = [
  { id: 'live', label: 'Intersection Demo' },
  { id: 'analytics', label: 'Safety Analytics' },
]

const PILLS = ['Camera input (planned)', 'YOLO (planned)', 'Tracking (planned)', 'ESP32 (planned)', 'SUMO (offline research)']

export default function Header({ tab, setTab }) {
  return (
    <header className="border-b border-slate-800 bg-slate-950/80 backdrop-blur sticky top-0 z-10">
      <div className="mx-auto max-w-[1500px] px-4 py-3 flex flex-wrap items-center gap-x-6 gap-y-3">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-amber-500 grid place-items-center text-slate-950 shadow-lg shadow-amber-500/20">
            <svg viewBox="0 0 24 24" className="h-6 w-6" fill="currentColor">
              <path d="M12 2 3 6v6c0 5 3.8 9.3 9 10 5.2-.7 9-5 9-10V6z" />
            </svg>
          </div>
          <div>
            <h1 className="text-lg font-bold leading-tight tracking-tight">
              SafePhase <span className="text-amber-400">AI</span>
            </h1>
            <p className="text-xs text-slate-400 -mt-0.5">Predict. Protect. Coordinate.</p>
          </div>
        </div>

        <nav className="flex gap-1 rounded-lg bg-slate-900 p-1 border border-slate-800">
          {TABS.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`px-4 py-1.5 rounded-md text-sm font-medium transition ${
                tab === t.id ? 'bg-amber-500 text-slate-950' : 'text-slate-300 hover:text-white'
              }`}
            >
              {t.label}
            </button>
          ))}
        </nav>

        <div className="ml-auto hidden md:flex items-center gap-2 text-xs">
          {PILLS.map((p) => (
            <span key={p} className="flex items-center gap-1.5 rounded-full border border-slate-800 bg-slate-900 px-2.5 py-1 text-slate-300">
              <span className="h-1.5 w-1.5 rounded-full bg-slate-500" />
              {p}
            </span>
          ))}
          <span className="rounded-full bg-sky-500/15 border border-sky-500/40 px-2.5 py-1 text-sky-300 font-medium">
            Browser simulation only
          </span>
        </div>
      </div>
    </header>
  )
}
