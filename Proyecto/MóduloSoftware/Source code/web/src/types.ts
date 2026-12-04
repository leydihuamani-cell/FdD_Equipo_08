export type Cat = 'papel' | 'plastico' | 'metal' | 'no_reconocido'
export const CATS: Cat[] = ['papel', 'plastico', 'metal', 'no_reconocido']
export const CAT_INFO: Record<Cat, { name: string; label: string; icon: string; color: string }> = {
  papel: { name: 'Papel y cartón', label: 'Azul', icon: '📄', color: '#3b82f6' },
  plastico: { name: 'Plástico', label: 'Blanco', icon: '🧴', color: '#cbd5e1' },
  metal: { name: 'Metal', label: 'Amarillo', icon: '🥫', color: '#facc15' },
  no_reconocido: { name: 'No reconocidos', label: 'Negro', icon: '❓', color: '#334155' },
}
export type Stage = 'deteccion' | 'identificacion' | 'transporte' | 'separacion' | 'almacenamiento'
export const STAGES: { id: Stage; label: string; icon: string }[] = [
  { id: 'deteccion', label: 'Detección', icon: '📡' }, { id: 'identificacion', label: 'Identificación', icon: '🧠' },
  { id: 'transporte', label: 'Transporte', icon: '➡️' }, { id: 'separacion', label: 'Separación', icon: '🔀' },
  { id: 'almacenamiento', label: 'Almacenamiento', icon: '📥' },
]
/** null = dato no disponible (nunca se inventan valores) */
export interface Bin { distanceCm: number | null; fillPct: number | null; ts: number | null }
export interface ClassEvent { id: string; category: Cat; ts: number; stored: boolean }
export interface Snapshot {
  kind: 'demo' | 'hardware' | 'unconfigured'
  link: boolean            // navegador <-> Firebase
  online: boolean          // ESP32 reportando (lastSeen reciente)
  lastSeen: number | null  // ms epoch del último dato del ESP32
  admin: boolean
  bins: Record<Cat, Bin>
  gasAdc: number | null; gasTs: number | null; gasHistory: number[]
  stage: Stage | null
  events: ClassEvent[]
  error?: string
}
export interface Calib { empty: number; full: number; warn: number; crit: number }
export const DEFAULT_CALIB: Calib = { empty: 30, full: 5, warn: 1500, crit: 2500 }
export const pctFromDistance = (d: number | null, c: Calib) =>
  d == null ? null : Math.round(Math.min(100, Math.max(0, ((c.empty - d) / (c.empty - c.full)) * 100)))
export interface DataSource { subscribe(cb: (s: Snapshot) => void): () => void }
export interface DemoControls {
  classify(c: Cat): void; setFill(c: Cat, pct: number): void; setGas(adc: number): void
  setOnline(o: boolean): void; reset(): void
}
const nb = (): Bin => ({ distanceCm: null, fillPct: null, ts: null })
export const emptySnapshot = (kind: Snapshot['kind']): Snapshot => ({
  kind, link: false, online: false, lastSeen: null, admin: false,
  bins: { papel: nb(), plastico: nb(), metal: nb(), no_reconocido: nb() },
  gasAdc: null, gasTs: null, gasHistory: [], stage: null, events: [],
})
