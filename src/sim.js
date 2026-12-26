// Simulated single smart intersection.
// Mimics what the real pipeline (YOLO -> ByteTrack -> TTC risk -> ESP32 LED -> SUMO request)
// would send to the dashboard. Replace Sim with a FastAPI/WebSocket feed later.

export const W = 800
export const H = 500

export const LANES = {
  N: { x: 370, y: -30, dx: 0, dy: 1, label: 'North' },
  S: { x: 430, y: H + 30, dx: 0, dy: -1, label: 'South' },
  W: { x: -30, y: 280, dx: 1, dy: 0, label: 'West' },
  E: { x: W + 30, y: 220, dx: -1, dy: 0, label: 'East' },
}

export const CROSSWALKS = [
  { id: 'cwN', name: 'North crossing', axis: 'x', fixed: 160, from: 322, to: 478 },
  { id: 'cwS', name: 'South crossing', axis: 'x', fixed: 340, from: 322, to: 478 },
  { id: 'cwW', name: 'West crossing', axis: 'y', fixed: 290, from: 172, to: 328 },
  { id: 'cwE', name: 'East crossing', axis: 'y', fixed: 510, from: 172, to: 328 },
]

export const KIND_LABEL = { ped: 'person', bike: 'motorcycle', car: 'car', bus: 'bus' }
export const KIND_NAME = { ped: 'Pedestrian', bike: 'Motorcycle', car: 'Car', bus: 'Bus' }

const rand = (a, b) => a + Math.random() * (b - a)
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)]
const clamp = (v, a, b) => Math.min(b, Math.max(a, v))
const RANK = { low: 0, medium: 1, high: 2 }
const STOP = 22 // distance from crossing centre to the vehicle stop line

const bodyDims = (e) => (e.dx === 0 ? [e.wid, e.len] : [e.len, e.wid])

export class Sim {
  constructor() {
    this.reset()
  }

  reset() {
    this.t = 0
    this.nextId = 1
    this.evId = 1
    this.reqId = 1
    this.ents = []
    this.events = []
    this.requests = []
    this.serial = []
    this.conflicts = []
    this.alerts = { N: false, S: false, E: false, W: false }
    this.stats = { detected: 0, highRisk: 0, ledActs: 0, prevented: 0, requests: 0, pedHeld: 0, slowed: 0, collisions: 0 }
    this.hit = new Set()
    this.spawnV = 0.5
    this.spawnP = 1.5
    this.score = 0
    this.protectUntil = 0
  }

  // ---------- spawning ----------
  spawnVehicle(laneKey, kind, speed) {
    laneKey = laneKey || pick(Object.keys(LANES))
    const lane = LANES[laneKey]
    const r = Math.random()
    kind = kind || (r < 0.5 ? 'car' : r < 0.88 ? 'bike' : 'bus')
    const dims = { car: [28, 14], bike: [16, 6], bus: [46, 16] }[kind]
    const clear = !this.ents.some(
      (e) => e.lane === laneKey && Math.hypot(e.x - lane.x, e.y - lane.y) < 70,
    )
    if (!clear) return null
    const vd = speed || (kind === 'bike' ? rand(85, 120) : kind === 'bus' ? rand(55, 75) : rand(65, 105))
    const e = {
      id: this.nextId++, kind, lane: laneKey, x: lane.x, y: lane.y, dx: lane.dx, dy: lane.dy,
      v: vd, vd, len: dims[0], wid: dims[1], conf: rand(0.82, 0.98), risk: 'low', ttc: null,
      yieldTo: null, yieldEvent: null, reaction: 0.8, yieldSince: 0,
      yielding: false, wasYield: false, yStart: 0,
    }
    this.ents.push(e)
    this.stats.detected++
    return e
  }

  spawnPed(cw, dir, startPos) {
    cw = cw || pick(CROSSWALKS)
    dir = dir || (Math.random() < 0.5 ? 1 : -1)
    const start = startPos ?? (dir > 0 ? cw.from - 10 : cw.to + 10)
    const end = dir > 0 ? cw.to + 14 : cw.from - 14
    const speed = rand(26, 38)
    const jitter = rand(-5, 5)
    const e = {
      id: this.nextId++, kind: 'ped', cw, dir, end, speed, conf: rand(0.8, 0.97),
      risk: 'low', ttc: null, dead: false, held: false, wasHeld: false,
      x: cw.axis === 'x' ? start : cw.fixed + jitter,
      y: cw.axis === 'x' ? cw.fixed + jitter : start,
      vx: cw.axis === 'x' ? dir * speed : 0,
      vy: cw.axis === 'x' ? 0 : dir * speed,
    }
    this.ents.push(e)
    this.stats.detected++
    return e
  }

  // A guaranteed demo conflict: pedestrian steps onto the north crossing as a car arrives.
  forceConflict() {
    const cw = CROSSWALKS[0]
    const car = this.spawnVehicle('N', Math.random() < 0.5 ? 'car' : 'bike', 105)
    if (!car) return
    if (Math.random() < 0.5) {
      // vehicle too close to stop: the pedestrian is held at the kerb
      car.y = 20
      this.spawnPed(cw, 1, 304)
    } else {
      // vehicle far enough: it brakes smoothly and the pedestrian crosses
      car.y = -60
      this.spawnPed(cw, 1, 330)
    }
  }

  // Geometry between a vehicle and a pedestrian's crossing (null if they cannot meet).
  geom(v, p) {
    const cw = p.cw
    if ((cw.axis === 'x' && v.dx !== 0) || (cw.axis === 'y' && v.dy !== 0)) return null
    const pos = cw.axis === 'x' ? v.y : v.x
    const dir = cw.axis === 'x' ? v.dy : v.dx
    const s = (pos - cw.fixed) * dir
    if (s - v.len / 2 > 14) return null // vehicle already clear of the crossing
    const d = -STOP - (s + v.len / 2) // distance from vehicle front to stop line (+ = before it)
    const off = (cw.axis === 'x' ? p.x : p.y) - (cw.axis === 'x' ? v.x : v.y)
    return { d, off, cH: v.wid / 2 + 14 }
  }

  // ---------- main step ----------
  step(dt) {
    this.t += dt

    this.spawnV -= dt
    if (this.spawnV <= 0) {
      this.spawnVehicle()
      this.spawnV = rand(1.1, 3.2)
    }
    this.spawnP -= dt
    if (this.spawnP <= 0) {
      this.spawnPed()
      this.spawnP = rand(2.2, 5)
    }

    const peds = this.ents.filter((e) => e.kind === 'ped' && !e.dead)
    const vehs = this.ents.filter((e) => e.kind !== 'ped')

    // pedestrians: wait at the kerb if an approaching vehicle cannot stop in time, otherwise walk
    for (const p of peds) {
      p.held = false
      for (const v of vehs) {
        const g = this.geom(v, p)
        if (!g || Math.abs(g.off) < g.cH || p.dir * g.off >= g.cH) continue
        const gap = -p.dir * g.off - g.cH // distance to the vehicle's lane edge
        if (gap > p.speed * dt + 1) continue
        const sd = v.v * 0.5 + (v.v * v.v) / 400 + 16 // reaction + braking distance + margin
        if (g.d < sd) { p.held = true; break }
      }
      if (p.held && !p.wasHeld) { p.wasHeld = true; this.stats.pedHeld++ }
      const sp = p.held ? 0 : p.speed * p.dir
      p.vx = p.cw.axis === 'x' ? sp : 0
      p.vy = p.cw.axis === 'x' ? 0 : sp
      p.x += p.vx * dt
      p.y += p.vy * dt
      const pos = p.cw.axis === 'x' ? p.x : p.y
      if (p.dir > 0 ? pos > p.end : pos < p.end) p.dead = true
    }

    // vehicles: brake smoothly for pedestrians who are on, or about to step onto, their lane
    for (const v of vehs) {
      let target = v.vd
      let yt = Infinity
      let emergency = false
      const was = v.yielding
      v.yielding = false
      const sd = v.v * 0.5 + (v.v * v.v) / 400 + 16
      for (const p of peds) {
        const g = this.geom(v, p)
        if (!g || p.dir * g.off >= g.cH) continue
        const inCorr = Math.abs(g.off) < g.cH
        const edge = -p.dir * g.off - g.cH
        if (inCorr || (edge < 30 && !p.held && g.d >= sd)) {
          v.yielding = true
          if (g.d <= 2) { if (inCorr) { emergency = true; yt = 0 } }
          else yt = Math.min(yt, Math.sqrt(2 * 130 * Math.max(0, g.d - 14)))
        }
      }
      if (v.yielding && !was) { v.yStart = this.t; if (!v.wasYield) { v.wasYield = true; this.stats.slowed++ } }
      if (v.yielding && (emergency || this.t - v.yStart >= 0.4)) target = Math.min(target, yt)
      let ahead = null
      let best = 1e9
      for (const o of this.ents) {
        if (o === v || o.lane !== v.lane) continue
        const d = (o.x - v.x) * v.dx + (o.y - v.y) * v.dy
        if (d > 0 && d < best) { best = d; ahead = o }
      }
      if (ahead) {
        const gap = best - (ahead.len + v.len) / 2 - 8
        if (gap < 30) target = Math.min(target, ahead.v * clamp(gap / 30, 0, 1))
      }
      const a = target < v.v ? (emergency ? 600 : 260) : 70
      v.v += clamp(target - v.v, -a * dt, a * dt)
      v.x += v.dx * v.v * dt
      v.y += v.dy * v.v * dt
    }

    // safety audit: count any real overlap between a pedestrian and a vehicle
    for (const p of peds) {
      for (const v of vehs) {
        const [w, h] = bodyDims(v)
        if (Math.abs(p.x - v.x) < w / 2 + 4 && Math.abs(p.y - v.y) < h / 2 + 4) {
          const k = `${v.id}-${p.id}`
          if (!this.hit.has(k)) { this.hit.add(k); this.stats.collisions++ }
        }
      }
    }

    this.computeRisk()
    this.clearYields()
    this.resolveRequests()

    this.ents = this.ents.filter((e) => {
      if (e.dead) return false
      if (e.kind === 'ped') return true
      return e.x > -70 && e.x < W + 70 && e.y > -70 && e.y < H + 70
    })

    this.alerts = { N: false, S: false, E: false, W: false }
    for (const v of this.ents) if (v.yieldTo) this.alerts[v.lane] = true

    const minTtc = this.conflicts.length ? Math.min(...this.conflicts.map((c) => c.ttc)) : null
    const target = minTtc === null ? 0 : clamp(100 * (1 - minTtc / 4), 0, 100)
    this.score += (target - this.score) * Math.min(1, dt * 6)
    this.minTtc = minTtc
  }

  computeRisk() {
    this.conflicts = []
    for (const e of this.ents) { e.risk = 'low'; e.ttc = null }
    const peds = this.ents.filter((e) => e.kind === 'ped')
    const vehs = this.ents.filter((e) => e.kind !== 'ped')
    for (const p of peds) {
      for (const v of vehs) {
        const rx = p.x - v.x
        const ry = p.y - v.y
        const vx = p.vx - v.dx * v.v
        const vy = p.vy - v.dy * v.v
        const s2 = vx * vx + vy * vy
        if (s2 < 4) continue
        const tca = -(rx * vx + ry * vy) / s2
        if (tca < 0 || tca > 4.5) continue
        const dmin = Math.hypot(rx + vx * tca, ry + vy * tca)
        if (dmin > v.wid / 2 + 10) continue
        const pPos = p.cw.axis === 'x' ? p.x + p.vx * tca : p.y + p.vy * tca
        if (pPos < p.cw.from - 6 || pPos > p.cw.to + 6) continue
        const level = tca < 2 ? 'high' : tca < 3.5 ? 'medium' : null
        if (!level) continue
        for (const e of [p, v]) {
          if (RANK[level] > RANK[e.risk]) e.risk = level
          e.ttc = e.ttc === null ? tca : Math.min(e.ttc, tca)
        }
        this.conflicts.push({
          key: `${v.id}-${p.id}`, v, p, ttc: tca, level,
          cx: p.x + p.vx * tca, cy: p.y + p.vy * tca,
          pair: `Pedestrian ↔ ${KIND_NAME[v.kind]}`,
        })
        if (level === 'high' && !v.yieldTo) this.trigger(v, p, tca)
      }
    }
    this.conflicts.sort((a, b) => a.ttc - b.ttc)
  }

  trigger(v, p, ttc) {
    v.yieldTo = p
    v.reaction = rand(0.5, 1.1)
    v.yieldSince = this.t
    const ev = {
      id: this.evId++, ts: new Date(), pair: `Pedestrian ↔ ${KIND_NAME[v.kind]}`,
      location: p.cw.name, approach: LANES[v.lane].label, ttc, status: 'Mitigating',
    }
    v.yieldEvent = ev
    this.events.unshift(ev)
    this.events.length = Math.min(this.events.length, 40)
    this.stats.highRisk++
    this.stats.ledActs++
    this.serial.unshift({ id: this.evId + Math.random(), text: `LED[${v.lane}] ON  pattern=BLINK  ttc=${ttc.toFixed(1)}s` })
    this.requests.unshift({
      id: this.reqId++, ts: new Date(), location: p.cw.name,
      action: 'Extend pedestrian clearance +5 s', status: 'pending',
      resolveAt: this.t + 1.1, approve: Math.random() > 0.2, note: 'Awaiting controller',
    })
    this.requests.length = Math.min(this.requests.length, 8)
    this.stats.requests++
    this.serial.length = Math.min(this.serial.length, 8)
  }

  clearYields() {
    for (const v of this.ents) {
      const p = v.yieldTo
      if (!p) continue
      let clear = false
      if (p.dead) clear = true
      else if ((p.x - v.x) * v.dx + (p.y - v.y) * v.dy < -v.len / 2 - 6) clear = true
      else {
        const ax = p.cw.axis
        if ((ax === 'x' && v.dx !== 0) || (ax === 'y' && v.dy !== 0)) clear = true
        else {
          const pc = ax === 'x' ? p.x : p.y
          const lc = ax === 'x' ? v.x : v.y
          const sign = Math.sign(ax === 'x' ? p.vx : p.vy)
          if ((pc - lc) * sign > 45) clear = true
        }
      }
      if (clear) {
        v.yieldTo = null
        this.stats.prevented++
        if (v.yieldEvent) {
          v.yieldEvent.status = 'Resolved'
          v.yieldEvent.outcome = p.wasHeld ? 'Pedestrian held at kerb' : v.wasYield ? 'Vehicle slowed' : 'Cleared'
        }
        v.yieldEvent = null
        this.serial.unshift({ id: this.evId + Math.random(), text: `LED[${v.lane}] OFF  pedestrian cleared` })
        this.serial.length = Math.min(this.serial.length, 8)
      }
    }
  }

  resolveRequests() {
    for (const r of this.requests) {
      if (r.status !== 'pending' || this.t < r.resolveAt) continue
      if (r.approve) {
        r.status = 'approved'
        r.note = 'Controller accepted'
        this.protectUntil = this.t + 6
      } else {
        r.status = 'rejected'
        r.note = 'Blocked by min-green safety constraint'
      }
    }
  }

  signalState() {
    if (this.protectUntil > this.t) {
      return { phase: 'All-red · pedestrian protection', heads: { NS: 'red', EW: 'red' }, protect: true, remaining: this.protectUntil - this.t }
    }
    const c = this.t % 24
    if (c < 10) return { phase: 'North–South green', heads: { NS: 'green', EW: 'red' }, protect: false, remaining: 10 - c }
    if (c < 12) return { phase: 'All-red clearance', heads: { NS: 'red', EW: 'red' }, protect: false, remaining: 12 - c }
    if (c < 22) return { phase: 'East–West green', heads: { NS: 'red', EW: 'green' }, protect: false, remaining: 22 - c }
    return { phase: 'All-red clearance', heads: { NS: 'red', EW: 'red' }, protect: false, remaining: 24 - c }
  }

  snapshot() {
    const counts = { ped: 0, bike: 0, car: 0, bus: 0 }
    for (const e of this.ents) counts[e.kind]++
    const minTtc = this.minTtc ?? null
    const level = minTtc === null ? 'low' : minTtc < 2 ? 'high' : 'medium'
    return {
      t: this.t,
      counts,
      score: Math.round(this.score),
      minTtc,
      level,
      alerts: { ...this.alerts },
      events: this.events.map((e) => ({ ...e })),
      requests: this.requests.map((r) => ({ ...r })),
      serial: this.serial.map((s) => ({ ...s })),
      stats: { ...this.stats },
      signal: this.signalState(),
      conflicts: this.conflicts.slice(0, 4).map((c) => ({ key: c.key, pair: c.pair, ttc: c.ttc, level: c.level, where: c.p.cw.name })),
    }
  }
}
