import { useEffect, useRef } from 'react'
import { W, H, CROSSWALKS, KIND_LABEL } from '../sim.js'

const RISK_COLOR = { low: '#34d399', medium: '#fbbf24', high: '#f87171' }
const BODY_COLOR = { car: '#60a5fa', bike: '#c084fc', bus: '#2dd4bf', ped: '#f8fafc' }

function dims(e) {
  if (e.kind === 'ped') return [14, 14]
  return e.dx === 0 ? [e.wid, e.len] : [e.len, e.wid]
}

function drawScene(ctx, sim) {
  ctx.clearRect(0, 0, W, H)
  ctx.fillStyle = '#0a1120'
  ctx.fillRect(0, 0, W, H)

  // roads
  ctx.fillStyle = '#1b2638'
  ctx.fillRect(335, 0, 130, H)
  ctx.fillRect(0, 185, W, 130)

  // centre dashes
  ctx.strokeStyle = '#64748b'
  ctx.lineWidth = 2
  ctx.setLineDash([14, 12])
  ctx.beginPath()
  ctx.moveTo(400, 0); ctx.lineTo(400, 185)
  ctx.moveTo(400, 315); ctx.lineTo(400, H)
  ctx.moveTo(0, 250); ctx.lineTo(335, 250)
  ctx.moveTo(465, 250); ctx.lineTo(W, 250)
  ctx.stroke()
  ctx.setLineDash([])

  // zebra crossings
  ctx.fillStyle = 'rgba(226,232,240,0.55)'
  for (const cw of CROSSWALKS) {
    if (cw.axis === 'x') {
      for (let x = 339; x < 463; x += 14) ctx.fillRect(x, cw.fixed - 10, 7, 20)
    } else {
      for (let y = 189; y < 313; y += 14) ctx.fillRect(cw.fixed - 10, y, 20, 7)
    }
  }

  // predicted conflicts
  const pulse = 0.5 + 0.5 * Math.sin(sim.t * 8)
  for (const c of sim.conflicts) {
    const col = RISK_COLOR[c.level]
    ctx.strokeStyle = col
    ctx.lineWidth = 1.5
    ctx.setLineDash([5, 5])
    ctx.beginPath()
    ctx.moveTo(c.v.x, c.v.y)
    ctx.lineTo(c.cx, c.cy)
    ctx.moveTo(c.p.x, c.p.y)
    ctx.lineTo(c.cx, c.cy)
    ctx.stroke()
    ctx.setLineDash([])
    ctx.fillStyle = col + (c.level === 'high' ? '55' : '33')
    ctx.beginPath()
    ctx.arc(c.cx, c.cy, 18 + (c.level === 'high' ? pulse * 8 : 0), 0, Math.PI * 2)
    ctx.fill()
    ctx.fillStyle = col
    ctx.font = 'bold 11px ui-monospace, monospace'
    ctx.fillText(`TTC ${c.ttc.toFixed(1)}s`, c.cx + 22, c.cy - 8)
  }

  // road users
  for (const e of sim.ents) {
    if (e.kind === 'ped') {
      ctx.fillStyle = e.held ? '#fbbf24' : BODY_COLOR.ped
      ctx.beginPath()
      ctx.arc(e.x, e.y, 4.5, 0, Math.PI * 2)
      ctx.fill()
      if (e.held) {
        ctx.strokeStyle = '#fbbf24'
        ctx.lineWidth = 1.5
        ctx.beginPath()
        ctx.arc(e.x, e.y, 9 + 2 * Math.sin(sim.t * 8), 0, Math.PI * 2)
        ctx.stroke()
        ctx.fillStyle = '#fbbf24'
        ctx.font = 'bold 10px ui-monospace, monospace'
        ctx.fillText('✋ WAIT', e.x - 18, e.y + 24)
      }
    } else {
      ctx.fillStyle = BODY_COLOR[e.kind]
      const [w, h] = dims(e)
      ctx.beginPath()
      ctx.roundRect(e.x - w / 2, e.y - h / 2, w, h, 3)
      ctx.fill()
      if (e.yielding && e.v < e.vd - 3) {
        ctx.fillStyle = '#ef4444'
        const bx = e.x - e.dx * (e.len / 2) , by = e.y - e.dy * (e.len / 2)
        ctx.fillRect(bx - 3, by - 3, 6, 6)
      }
    }

    // detection box + label (YOLO / ByteTrack style)
    const [w, h] = dims(e)
    const pad = 4
    const col = RISK_COLOR[e.risk]
    ctx.strokeStyle = col
    ctx.lineWidth = e.risk === 'low' ? 1 : 2
    ctx.strokeRect(e.x - w / 2 - pad, e.y - h / 2 - pad, w + pad * 2, h + pad * 2)
    const speed = e.kind === 'ped' ? '' : ` ${Math.round(e.v * 0.45)}km/h`
    const label = `${KIND_LABEL[e.kind]} #${e.id} ${e.conf.toFixed(2)}${speed}`
    ctx.font = '9px ui-monospace, monospace'
    const tw = ctx.measureText(label).width + 6
    const lx = e.x - w / 2 - pad
    const ly = e.y - h / 2 - pad - 12
    ctx.fillStyle = col
    ctx.fillRect(lx, ly, tw, 12)
    ctx.fillStyle = '#04101c'
    ctx.fillText(label, lx + 3, ly + 9)
  }

  // camera overlay
  ctx.font = 'bold 11px ui-monospace, monospace'
  ctx.fillStyle = '#e2e8f0'
  ctx.fillText('CAM-01 · INTERSECTION A · SIMULATED FEED', 14, 22)
  ctx.fillStyle = Math.floor(sim.t * 1.5) % 2 ? '#ef4444' : '#7f1d1d'
  ctx.beginPath()
  ctx.arc(W - 62, 18, 5, 0, Math.PI * 2)
  ctx.fill()
  ctx.fillStyle = '#e2e8f0'
  ctx.fillText('LIVE', W - 50, 22)

  // legend
  ctx.font = '10px ui-monospace, monospace'
  let lx = 14
  for (const [name, col] of [['LOW', RISK_COLOR.low], ['MEDIUM', RISK_COLOR.medium], ['HIGH', RISK_COLOR.high]]) {
    ctx.fillStyle = col
    ctx.fillRect(lx, H - 22, 10, 10)
    ctx.fillStyle = '#cbd5e1'
    ctx.fillText(name, lx + 14, H - 13)
    lx += 70
  }
}

export default function IntersectionView({ simRef }) {
  const canvasRef = useRef(null)

  useEffect(() => {
    const canvas = canvasRef.current
    const ctx = canvas.getContext('2d')
    ctx.setTransform(2, 0, 0, 2, 0, 0)
    let raf
    const loop = () => {
      drawScene(ctx, simRef.current)
      raf = requestAnimationFrame(loop)
    }
    loop()
    return () => cancelAnimationFrame(raf)
  }, [simRef])

  return (
    <canvas
      ref={canvasRef}
      width={W * 2}
      height={H * 2}
      className="w-full rounded-xl border border-slate-800 bg-slate-950"
      style={{ aspectRatio: `${W} / ${H}` }}
    />
  )
}
