import { initializeApp } from 'firebase/app'
import { getAuth, onAuthStateChanged, signInAnonymously } from 'firebase/auth'
import { getDatabase, limitToLast, onValue, query, ref } from 'firebase/database'
import { CATS, Cat, ClassEvent, DataSource, Snapshot, Stage, emptySnapshot } from '../types'
const E = import.meta.env
export const isFirebaseConfigured = !!(E.VITE_FIREBASE_API_KEY && E.VITE_FIREBASE_DATABASE_URL && E.VITE_FIREBASE_PROJECT_ID)
const ROOT = E.VITE_DB_ROOT || 'selecta/v1'
const STALE_MS = (Number(E.VITE_STALE_SECONDS) || 20) * 1000
const num = (v: unknown) => (typeof v === 'number' && isFinite(v) ? v : null)

/** Contrato PROVISIONAL (ver README). Solo lectura: la app nunca escribe ni controla actuadores. */
export class FirebaseSource implements DataSource {
  subscribe(cb: (s: Snapshot) => void) {
    if (!isFirebaseConfigured) { cb({ ...emptySnapshot('unconfigured'), error: 'Firebase no está configurado (falta .env).' }); return () => {} }
    let s = emptySnapshot('hardware'); const push = (p: Partial<Snapshot>) => { s = { ...s, ...p }; cb(s) }
    const app = initializeApp({ apiKey: E.VITE_FIREBASE_API_KEY, authDomain: E.VITE_FIREBASE_AUTH_DOMAIN,
      databaseURL: E.VITE_FIREBASE_DATABASE_URL, projectId: E.VITE_FIREBASE_PROJECT_ID, appId: E.VITE_FIREBASE_APP_ID }, 'selecta-' + Date.now())
    const auth = getAuth(app), db = getDatabase(app); const offs: (() => void)[] = []
    const err = (e: Error) => push({ error: e.message })
    const stale = () => push({ online: s.link && s.lastSeen != null && Date.now() - s.lastSeen < STALE_MS })
    const t = window.setInterval(stale, 3000)
    offs.push(onAuthStateChanged(auth, async u => {
      if (!u) { signInAnonymously(auth).catch(err); return }   // visitantes: solo lectura
      push({ admin: (await u.getIdTokenResult()).claims.admin === true })
    }))
    const listen = (path: string, fn: (v: any) => void) => offs.push(onValue(ref(db, `${ROOT}/${path}`), x => fn(x.val()), err))
    offs.push(onValue(ref(db, '.info/connected'), x => { push({ link: x.val() === true }); stale() }))
    listen('device/lastSeen', v => { push({ lastSeen: num(v) }); stale() })
    listen('bins', v => { const b = { ...s.bins }
      CATS.forEach(c => { const r = v?.[c]; b[c] = { distanceCm: num(r?.distance_cm), fillPct: num(r?.fill_pct), ts: num(r?.ts) } }); push({ bins: b }) })
    listen('gas', v => { const a = num(v?.adc); push({ gasAdc: a, gasTs: num(v?.ts), gasHistory: a == null ? s.gasHistory : [...s.gasHistory, a].slice(-40) }) })
    listen('process/stage', v => push({ stage: (v as Stage) ?? null }))
    // Eventos: la clave de Firebase es el ID único => sin duplicados al reconectar.
    offs.push(onValue(query(ref(db, `${ROOT}/events`), limitToLast(200)), x => {
      const evs: ClassEvent[] = []
      x.forEach(ch => { const r = ch.val(); if (CATS.includes(r?.category) && num(r?.ts) != null)
        evs.push({ id: ch.key as string, category: r.category as Cat, ts: r.ts, stored: r.stored === true }) })
      push({ events: evs })
    }, err))
    return () => { offs.forEach(f => f()); clearInterval(t) }
  }
}
