import { useCallback, useEffect, useState } from 'react'
import Header from './components/Header.jsx'
import { api } from './api.js'

const CARD = 'card p-4'
const BUTTON = 'rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm font-medium hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-40 transition'
const RISK = {
  HIGH: 'text-red-300 bg-red-500/15 border-red-500/40',
  MEDIUM: 'text-amber-300 bg-amber-500/15 border-amber-500/40',
  LOW: 'text-emerald-300 bg-emerald-500/15 border-emerald-500/40',
  UNKNOWN: 'text-slate-300 bg-slate-500/15 border-slate-500/40',
}

function Metric({ label, value, detail, color = 'text-slate-100' }) {
  return <div className={CARD}>
    <p className="text-xs uppercase tracking-wide text-slate-400">{label}</p>
    <p className={`mt-1 text-3xl font-bold tabular-nums ${color}`}>{value}</p>
    <p className="mt-1 text-xs text-slate-500">{detail}</p>
  </div>
}

function Empty({ children, columns = 1 }) {
  return <div className="py-8 text-center text-sm text-slate-500" style={{ gridColumn: `span ${columns}` }}>{children}</div>
}

function formatTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleTimeString()
}

export default function App() {
  const [tab, setTab] = useState('live')
  const [apiOnline, setApiOnline] = useState(false)
  const [health, setHealth] = useState(null)
  const [processing, setProcessing] = useState(null)
  const [detections, setDetections] = useState(null)
  const [events, setEvents] = useState([])
  const [totalEvents, setTotalEvents] = useState(0)
  const [device, setDevice] = useState(null)
  const [source, setSource] = useState('0')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const refresh = useCallback(async () => {
    try {
      const [healthData, processingData, detectionData, eventData, deviceData] = await Promise.all([
        api.health(), api.processing(), api.detections(), api.events(), api.device(),
      ])
      setHealth(healthData)
      setProcessing(processingData)
      setDetections(detectionData)
      setEvents(eventData.items || [])
      setTotalEvents(eventData.total || 0)
      setDevice(deviceData)
      setApiOnline(true)
      setError(processingData.last_error || '')
    } catch (err) {
      setApiOnline(false)
      setHealth(null)
      setProcessing(null)
      setDetections(null)
      setDevice(null)
      setError(err.message || 'Backend is unavailable')
    }
  }, [])

  useEffect(() => {
    let active = true
    const poll = async () => { if (active) await refresh() }
    poll()
    const timer = window.setInterval(poll, 1000)
    return () => { active = false; window.clearInterval(timer) }
  }, [refresh])

  const start = async () => {
    setBusy(true)
    setError('')
    try { await api.start(source.trim()); await refresh() }
    catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  const stop = async () => {
    setBusy(true)
    try { await api.stop(); await refresh() }
    catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  const clearWarning = async () => {
    setBusy(true)
    try { await api.clearWarning(); await refresh() }
    catch (err) { setError(err.message) }
    finally { setBusy(false) }
  }

  const running = ['starting', 'running', 'stopping'].includes(processing?.status)
  const tracks = detections?.tracks || []
  const counts = detections?.counts || {}
  const level = processing?.current_risk_level || 'UNKNOWN'

  return <div className="min-h-screen">
    <Header tab={tab} setTab={setTab} apiOnline={apiOnline} processing={processing?.status || 'unavailable'} />
    <main className="mx-auto max-w-[1500px] px-4 py-4 space-y-4">
      <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-2 text-xs text-amber-100">
        ADVISORY PROTOTYPE ONLY. No traffic signal, vehicle or road infrastructure is controlled. Camera inference and risk accuracy are not safety validated.
      </div>

      {!apiOnline && <div role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-200">
        Backend unavailable. Live detections and risk events are not shown. Start the FastAPI service and retry. {error}
      </div>}
      {error && apiOnline && <div role="alert" className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-100">{error}</div>}

      {tab === 'live' ? <>
        <section className="card p-4">
          <div className="flex flex-wrap items-end gap-3">
            <div className="mr-auto">
              <h2 className="font-semibold">Video and camera processing</h2>
              <p className="mt-1 text-xs text-slate-400">Enter a local video path or webcam index (0). Video is processed locally by the backend.</p>
            </div>
            <label className="text-xs text-slate-400">Source
              <input className="mt-1 block w-64 max-w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
                value={source} onChange={(e) => setSource(e.target.value)} placeholder="0 or data/samples/clip.mp4" disabled={running || !apiOnline} />
            </label>
            {!running ? <button className="rounded-lg bg-amber-400 px-4 py-2 text-sm font-semibold text-slate-950 disabled:opacity-40"
              onClick={start} disabled={busy || !apiOnline || !source.trim()}>Start processing</button>
              : <button className={BUTTON} onClick={stop} disabled={busy || !apiOnline}>Stop processing</button>}
          </div>
          <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-xs text-slate-400">
            <span>Status: <b className="text-slate-200">{processing?.status || 'unavailable'}</b></span>
            <span>Source: <b className="text-slate-200">{processing?.source || '—'}</b></span>
            <span>Frames: <b className="text-slate-200">{processing?.frames_processed ?? '—'}</b></span>
            <span>Risk engine: <b className="text-slate-200">{processing?.risk_status || 'unavailable'}</b></span>
          </div>
        </section>

        <section className="grid grid-cols-2 xl:grid-cols-4 gap-3">
          <Metric label="Tracked objects in latest frame" value={detections ? tracks.filter((t) => t.track_state !== 'LOST').length : '—'} detail="From backend perception snapshot" color="text-sky-300" />
          <Metric label="Pedestrians" value={detections ? (counts.person || 0) : '—'} detail="Latest backend frame" color="text-sky-300" />
          <Metric label="Motorcycles" value={detections ? (counts.motorcycle || 0) : '—'} detail="Latest backend frame" color="text-amber-300" />
          <Metric label="Stored risk events" value={apiOnline ? totalEvents : '—'} detail="SQLite history" color="text-slate-100" />
        </section>

        <section className="grid xl:grid-cols-3 gap-4">
          <div className="card p-4 xl:col-span-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div><h2 className="font-semibold">Latest tracked objects</h2><p className="text-xs text-slate-500">Backend data only; no annotated video preview is served.</p></div>
              <span className="text-xs text-slate-400">{tracks.length} observations</span>
            </div>
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-sm">
                <thead><tr className="text-left text-xs uppercase tracking-wide text-slate-500">
                  <th className="py-2 pr-3">Track</th><th className="py-2 pr-3">Class</th><th className="py-2 pr-3">Confidence</th><th className="py-2 pr-3">State</th><th className="py-2">Frame time</th>
                </tr></thead>
                <tbody>{tracks.length === 0 ? <tr><td colSpan="5"><Empty columns={5}>{apiOnline ? 'No tracked objects in the latest frame.' : 'No live data available.'}</Empty></td></tr> : tracks.slice(0, 20).map((track) =>
                  <tr key={`${track.track_id}-${track.timestamp_s}`} className="border-t border-slate-800/80">
                    <td className="py-2 pr-3 font-mono text-xs">{track.track_id}</td><td className="py-2 pr-3">{track.class_name}</td>
                    <td className="py-2 pr-3">{Number(track.confidence).toFixed(2)}</td><td className="py-2 pr-3">{track.track_state}</td><td className="py-2 font-mono text-xs text-slate-400">{Number(track.timestamp_s).toFixed(2)}s</td>
                  </tr>)}</tbody>
              </table>
            </div>
          </div>

          <div className="space-y-4">
            <section className={CARD}>
              <div className="flex items-center justify-between"><h2 className="font-semibold">Current risk status</h2>
                <span className={`rounded-full border px-2.5 py-0.5 text-xs font-bold ${RISK[level] || RISK.UNKNOWN}`}>{level}</span>
              </div>
              <p className="mt-3 text-sm text-slate-300">{processing?.risk_status === 'CALIBRATION_UNAVAILABLE'
                ? 'Calibration is not valid. Metric conflict analysis and warnings are suppressed.'
                : level === 'UNKNOWN' ? 'No current risk event is available from the backend.' : 'Current level from a backend risk event.'}</p>
              <p className="mt-2 text-xs text-slate-500">Prototype risk category, not a crash probability or safety guarantee.</p>
            </section>
            <section className={CARD}>
              <div className="flex items-center justify-between gap-2"><h2 className="font-semibold">ESP32 warning device</h2>
                <span className={`rounded-full border px-2 py-0.5 text-xs ${device?.connected ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300' : 'border-slate-700 bg-slate-900 text-slate-400'}`}>
                  {device?.connected ? 'Connected' : device?.enabled ? 'Offline' : 'Disabled'}
                </span>
              </div>
              <p className="mt-3 text-sm text-slate-300">Last device status: {device?.last_status || 'unavailable'}</p>
              <p className="mt-1 break-all text-xs text-slate-500">Last acknowledgement: {device?.last_ack?.message_id || 'none'}</p>
              {device?.last_error && <p className="mt-2 text-xs text-amber-200">{device.last_error}</p>}
              {device?.connected && <button className={`${BUTTON} mt-3`} onClick={clearWarning} disabled={busy}>Clear advisory indicator</button>}
              <p className="mt-2 text-[11px] text-slate-500">No physical device is assumed to be connected unless the backend reports a matching acknowledgement.</p>
            </section>
          </div>
        </section>

        <EventTable events={events.slice(0, 8)} title="Recent backend risk events" empty={apiOnline ? 'No risk events have been recorded.' : 'Risk history unavailable while the backend is offline.'} />

        <section className={CARD}>
          <h2 className="font-semibold">Signal and simulation status</h2>
          <p className="mt-2 text-sm text-slate-300">No traffic signal or vehicle is connected. SUMO remains an offline research simulation and is not part of this pipeline.</p>
        </section>
      </> : <EventTable events={events} title="Risk event history" empty={apiOnline ? 'No risk events recorded in SQLite.' : 'Risk history unavailable while the backend is offline.'} />}
    </main>
  </div>
}

function EventTable({ events, title, empty }) {
  return <section className={CARD}>
    <div className="flex items-center justify-between"><h2 className="font-semibold">{title}</h2><span className="text-xs text-slate-400">{events.length} shown</span></div>
    <div className="mt-3 overflow-x-auto">
      <table className="w-full text-sm"><thead><tr className="text-left text-xs uppercase tracking-wide text-slate-500">
        <th className="py-2 pr-3">Time</th><th className="py-2 pr-3">Risk</th><th className="py-2 pr-3">Zone</th><th className="py-2 pr-3">Road users</th><th className="py-2 pr-3">TTC</th><th className="py-2">Reason</th>
      </tr></thead><tbody>{events.length === 0 ? <tr><td colSpan="6"><Empty columns={6}>{empty}</Empty></td></tr> : events.map((event) =>
        <tr key={event.event_id} className="border-t border-slate-800/80">
          <td className="py-2 pr-3 font-mono text-xs text-slate-400">{formatTime(event.timestamp_utc)}</td>
          <td className="py-2 pr-3"><span className={`rounded-full border px-2 py-0.5 text-xs font-bold ${RISK[event.risk_level] || RISK.UNKNOWN}`}>{event.risk_level}</span></td>
          <td className="py-2 pr-3">{event.conflict_zone_id}</td><td className="py-2 pr-3">{(event.class_names || []).join(' ↔ ')}</td>
          <td className="py-2 pr-3">{event.ttc_s == null ? '—' : `${Number(event.ttc_s).toFixed(2)} s`}</td>
          <td className="py-2 text-xs text-slate-400">{(event.reason_codes || []).join(', ')}</td>
        </tr>)}</tbody></table>
    </div>
  </section>
}
