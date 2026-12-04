import { CATS, Cat, DEFAULT_CALIB, DemoControls, DataSource, Snapshot, STAGES, emptySnapshot } from '../types'
const dist = (p: number) => +(DEFAULT_CALIB.empty - (p / 100) * (DEFAULT_CALIB.empty - DEFAULT_CALIB.full)).toFixed(1)
const START: Record<Cat, number> = { papel: 32, plastico: 55, metal: 18, no_reconocido: 8 }
/** Datos 100 % simulados. Nunca se escriben en Firebase ni se mezclan con datos reales. */
export class DemoSource implements DataSource, DemoControls {
  private s: Snapshot = emptySnapshot('demo'); private l = new Set<(s: Snapshot) => void>()
  private pct: Record<Cat, number> = { ...START }; private gas = 600; private timers: number[] = []; private busy = false
  constructor() { this.reset(true) }
  subscribe(cb: (s: Snapshot) => void) {
    this.l.add(cb); cb(this.s)
    const t = window.setInterval(() => { if (this.s.online) this.tick() }, 1500)
    return () => { this.l.delete(cb); clearInterval(t); this.timers.forEach(clearTimeout) }
  }
  private emit(p: Partial<Snapshot>) { this.s = { ...this.s, ...p }; this.l.forEach(f => f(this.s)) }
  private bins() { const n = Date.now(); const b = { ...this.s.bins }
    CATS.forEach(c => (b[c] = { distanceCm: dist(this.pct[c]), fillPct: this.pct[c], ts: n })); return b }
  private tick() { const n = Date.now(); const g = Math.max(0, Math.round(this.gas + (Math.random() - 0.5) * 60))
    this.emit({ lastSeen: n, bins: this.bins(), gasAdc: g, gasTs: n, gasHistory: [...this.s.gasHistory, g].slice(-40) }) }
  classify(c: Cat) {
    if (this.busy || !this.s.online) return; this.busy = true
    STAGES.forEach((st, i) => this.timers.push(window.setTimeout(() => {
      this.emit({ stage: st.id })
      if (i === STAGES.length - 1) this.timers.push(window.setTimeout(() => {
        this.pct[c] = Math.min(100, this.pct[c] + 4)
        const ev = { id: 'demo-' + Date.now() + '-' + Math.random().toString(36).slice(2, 6), category: c, ts: Date.now(), stored: true }
        this.emit({ stage: null, bins: this.bins(), events: [...this.s.events, ev] }); this.busy = false
      }, 900))
    }, i * 1100)))
  }
  setFill(c: Cat, p: number) { this.pct[c] = p; this.emit({ bins: this.bins() }) }
  setGas(a: number) { this.gas = a; this.tick() }
  setOnline(o: boolean) { this.emit({ online: o, link: o, lastSeen: o ? Date.now() : this.s.lastSeen }) }
  reset(silent = false) {
    this.pct = { ...START }; this.gas = 600; this.busy = false; const n = Date.now()
    const ev = Array.from({ length: 24 }, (_, i) => ({ id: 'seed-' + i, category: CATS[(i * 7 + (i % 3)) % 4] as Cat,
      ts: n - (i + 1) * 3 * 3600_000, stored: true })).reverse()
    this.s = { ...emptySnapshot('demo'), link: true, online: true, admin: true, lastSeen: n, bins: this.bins(), gasAdc: 600, gasTs: n,
      gasHistory: Array(20).fill(600), events: ev }
    if (!silent) this.l.forEach(f => f(this.s))
  }
}
