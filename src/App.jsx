import { useEffect, useRef, useState } from 'react'
import { Sim } from './sim.js'
import Header from './components/Header.jsx'
import StatCards from './components/StatCards.jsx'
import IntersectionView from './components/IntersectionView.jsx'
import RiskPanel from './components/RiskPanel.jsx'
import LedDisplay from './components/LedDisplay.jsx'
import SignalPanel from './components/SignalPanel.jsx'
import EventLog from './components/EventLog.jsx'
import Analytics from './components/Analytics.jsx'

export default function App() {
  const simRef = useRef(null)
  if (!simRef.current) simRef.current = new Sim()
  const [snap, setSnap] = useState(() => simRef.current.snapshot())
  const [tab, setTab] = useState('live')
  const [running, setRunning] = useState(true)
  const [speed, setSpeed] = useState(1)
  const ctl = useRef({ running, speed })
  ctl.current = { running, speed }

  useEffect(() => {
    let raf
    let last = performance.now()
    let lastSnap = 0
    const loop = (now) => {
      const dt = Math.min(0.05, (now - last) / 1000)
      last = now
      if (ctl.current.running) {
        const steps = ctl.current.speed
        for (let i = 0; i < steps; i++) simRef.current.step(dt)
      }
      if (now - lastSnap > 120) {
        lastSnap = now
        setSnap(simRef.current.snapshot())
      }
      raf = requestAnimationFrame(loop)
    }
    raf = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(raf)
  }, [])

  const btn = 'rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-sm hover:bg-slate-800 transition'

  return (
    <div className="min-h-screen">
      <Header tab={tab} setTab={setTab} />
      <main className="mx-auto max-w-[1500px] px-4 py-4 space-y-4">
        <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2 text-xs text-amber-200">
          DEMONSTRATION ONLY: this browser app uses a synthetic intersection simulation. It is not connected to a live camera, YOLO inference, an ESP32 device, or a public traffic-signal controller.
        </div>
        {tab === 'live' ? (
          <>
            <StatCards snap={snap} />
            <div className="grid xl:grid-cols-3 gap-4">
              <div className="xl:col-span-2 space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="font-semibold mr-auto">Intersection simulation</h2>
                  <button className={btn} onClick={() => setRunning((r) => !r)}>
                    {running ? '⏸ Pause' : '▶ Resume'}
                  </button>
                  <button className={btn} onClick={() => setSpeed((s) => (s === 1 ? 2 : 1))}>
                    Speed {speed}×
                  </button>
                  <button
                    className="rounded-lg bg-red-500 hover:bg-red-400 text-white font-semibold px-3 py-1.5 text-sm transition"
                    onClick={() => simRef.current.forceConflict()}
                  >
                    ⚠ Simulate conflict
                  </button>
                </div>
                <IntersectionView simRef={simRef} />
              </div>
              <div className="space-y-4">
                <RiskPanel snap={snap} />
                <LedDisplay snap={snap} />
              </div>
            </div>
            <div className="grid xl:grid-cols-3 gap-4">
              <div className="xl:col-span-2"><EventLog snap={snap} /></div>
              <SignalPanel snap={snap} />
            </div>
          </>
        ) : (
          <Analytics snap={snap} />
        )}
      </main>
    </div>
  )
}
