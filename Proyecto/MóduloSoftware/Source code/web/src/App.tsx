import { useEffect, useMemo, useRef, useState } from 'react'
import QRCode from 'qrcode'
import { CATS, CAT_INFO, Calib, Cat, DEFAULT_CALIB, DemoControls, STAGES, Snapshot, emptySnapshot, pctFromDistance } from './types'
import { DemoSource, createSource } from './services'

type Tab = 'inicio' | 'contenedores' | 'stats' | 'alertas' | 'config'
type Mode = 'demo' | 'hardware'
interface Alert { id: string; kind: 'info' | 'warn' | 'crit'; icon: string; title: string; text: string; ts: number; read: boolean }
const SLOGAN = 'Separa hoy, transforma el mañana'
const fmt = (t: number | null) => (t ? new Date(t).toLocaleString('es-PE') : '—')
const ls = <T,>(k: string, d: T): T => { try { const v = localStorage.getItem('selecta.' + k); return v ? JSON.parse(v) : d } catch { return d } }
const save = (k: string, v: unknown) => { try { localStorage.setItem('selecta.' + k, JSON.stringify(v)) } catch { /* modo privado */ } }
const binLevel = (p: number | null) => (p == null ? 'nd' : p >= 90 ? 'crit' : p >= 70 ? 'warn' : 'ok')
const COL = { ok: '#10b981', warn: '#f59e0b', crit: '#ef4444', nd: '#94a3b8' }

function Logo({ size = 40 }: { size?: number }) {
  return <img src="/icon.svg" width={size} height={size} alt="Logotipo de SELECTA" className="rounded-xl" />
}
function Gauge({ value, color, label, size = 110 }: { value: number | null; color: string; label?: string; size?: number }) {
  const r = 42, c = 2 * Math.PI * r, v = value ?? 0
  return <svg width={size} height={size} viewBox="0 0 100 100" role="img" aria-label={`${label ?? 'valor'}: ${value ?? 'no disponible'}`}>
    <circle cx="50" cy="50" r={r} fill="none" stroke="currentColor" className="text-slate-200 dark:text-slate-700" strokeWidth="9" />
    <circle cx="50" cy="50" r={r} fill="none" stroke={color} strokeWidth="9" strokeLinecap="round" strokeDasharray={c}
      strokeDashoffset={c * (1 - v / 100)} transform="rotate(-90 50 50)" style={{ transition: 'stroke-dashoffset .8s' }} />
    <text x="50" y="55" textAnchor="middle" className="fill-slate-800 dark:fill-white" fontSize="20" fontWeight="700">{value == null ? '—' : value + '%'}</text>
  </svg>
}
function BinTank({ cat, pct }: { cat: Cat; pct: number | null }) {
  const lvl = binLevel(pct), p = pct ?? 0
  return <div className={`relative h-24 w-16 overflow-hidden rounded-b-2xl rounded-t-md border-4 ${lvl === 'crit' ? 'pulse-red' : ''}`} style={{ borderColor: CAT_INFO[cat].color }}>
    <div className="absolute inset-x-0 bottom-0 transition-all duration-1000" style={{ height: p + '%', background: `linear-gradient(${CAT_INFO[cat].color}cc,${COL[lvl]})` }}>
      <div className="wave absolute -top-2 left-0 flex w-[200%]"><div className="h-3 w-full rounded-full bg-white/40" /><div className="h-3 w-full rounded-full bg-white/40" /></div></div>
    <div className="absolute inset-0 grid place-items-center text-xl">{CAT_INFO[cat].icon}</div></div>
}
function LineChart({ data, color = '#10b981', min = 0, max }: { data: number[]; color?: string; min?: number; max?: number }) {
  if (data.length < 2) return <p className="py-6 text-center text-sm text-slate-400">Sin datos suficientes</p>
  const hi = max ?? Math.max(...data, 1), pts = data.map((v, i) => `${(i / (data.length - 1)) * 300},${70 - ((v - min) / (hi - min || 1)) * 64}`).join(' ')
  return <svg viewBox="0 0 300 76" className="w-full"><polyline points={pts} fill="none" stroke={color} strokeWidth="2.5" strokeLinejoin="round" /><polygon points={`0,76 ${pts} 300,76`} fill={color} opacity=".12" /></svg>
}
function Pipeline({ stage, mode }: { stage: Snapshot['stage']; mode: Snapshot['kind'] }) {
  const idx = STAGES.findIndex(s => s.id === stage)
  return <div>
    <div className="relative mb-3 h-7 overflow-hidden rounded-lg belt" aria-hidden>
      {idx >= 0 && <div className="absolute top-0.5 h-6 w-6 rounded-md bg-emerald-400 text-center text-sm transition-all duration-1000" style={{ left: `calc(${(idx / 4) * 100}% - ${idx * 6}px)` }}>♻️</div>}</div>
    <div className="flex justify-between">{STAGES.map((s, i) => <div key={s.id} className="flex flex-1 flex-col items-center gap-1 text-center">
      <div className={`grid h-10 w-10 place-items-center rounded-full text-lg transition ${i <= idx ? 'bg-emerald-500 shadow-[0_0_14px_#10b981] scale-110' : 'bg-slate-200 dark:bg-slate-700'}`}>{s.icon}</div>
      <span className={`text-[10px] ${i <= idx ? 'font-bold text-emerald-600' : 'text-slate-400'}`}>{s.label}</span></div>)}</div>
    {mode === 'hardware' && <p className="mt-2 text-[11px] text-slate-400">El ESP32 reporta decisiones de clasificación, no confirma la llegada al contenedor.</p>}
  </div>
}
function Celebration({ cat, count, demo, stored, onClose }: { cat: Cat; count: number; demo: boolean; stored: boolean; onClose: () => void }) {
  const [step, setStep] = useState(0), unk = cat === 'no_reconocido'
  useEffect(() => { const a = setTimeout(() => setStep(1), 1800), b = setTimeout(onClose, 5000); return () => { clearTimeout(a); clearTimeout(b) } }, [onClose])
  return <div onClick={onClose} className="fixed inset-0 z-50 grid place-items-center overflow-hidden bg-emerald-950/80 p-6 text-center text-white">
    <div className="absolute h-[140vmax] w-[140vmax] rounded-full bg-emerald-600/70" style={{ animation: 'grow 1.2s ease-out both' }} />
    {Array.from({ length: 16 }, (_, i) => <span key={i} className="absolute bottom-0 text-2xl" style={{ left: `${(i * 37) % 100}%`, animation: `rise ${2.5 + (i % 4) * 0.6}s ${i * 0.12}s ease-out both` }}>{i % 2 ? '🍃' : '♻️'}</span>)}
    {step === 0 ? <div className="relative">
      <div className="mx-auto grid h-24 w-24 place-items-center rounded-full bg-white text-5xl text-emerald-600" style={{ animation: 'pop .7s .3s both' }}>{unk ? '⚠️' : '✔'}</div>
      <p className="fadeup mt-5 text-2xl font-bold">{unk ? 'Residuo derivado al contenedor de no reconocidos' : '¡Residuo clasificado exitosamente!'}</p>
      <p className="fadeup mt-3 text-5xl">{CAT_INFO[cat].icon}</p>
      <p className="mt-1 text-lg">{CAT_INFO[cat].name} → contenedor {CAT_INFO[cat].label.toLowerCase()}</p>
      <p className="mt-2 text-sm opacity-80">Total clasificados: <b className="text-xl">{count}</b></p>
      <p className="mt-2 text-xs opacity-70">{demo ? 'Simulación – Datos simulados' : stored ? 'Almacenamiento finalizado según el firmware' : ''}</p>
    </div> : <div className="fadeup relative"><Logo size={64} /><h2 className="mt-4 text-3xl font-bold">«{SLOGAN}».</h2>
      <p className="mt-3 text-sm opacity-90">Cada residuo en su lugar es un paso hacia un futuro más sostenible.</p></div>}
  </div>
}

export default function App() {
  const [splash, setSplash] = useState(true)
  const [tab, setTab] = useState<Tab>('inicio')
  const [dark, setDark] = useState<boolean>(() => ls('dark', matchMedia('(prefers-color-scheme: dark)').matches))
  const [sound, setSound] = useState<boolean>(() => ls('sound', false))
  const [info, setInfo] = useState<boolean>(() => ls('info', true))
  const [mode, setMode] = useState<Mode>(() => ls('mode', 'hardware'))
  const [calib, setCalib] = useState<Calib>(() => ls('calib', DEFAULT_CALIB))
  const [snap, setSnap] = useState<Snapshot>(emptySnapshot('demo'))
  const [alerts, setAlerts] = useState<Record<Mode, Alert[]>>({ demo: [], hardware: [] })
  const [celeb, setCeleb] = useState<{ cat: Cat; stored: boolean } | null>(null)
  const [sel, setSel] = useState<Cat | null>(null)
  const [hist, setHist] = useState<Record<Cat, number[]>>({ papel: [], plastico: [], metal: [], no_reconocido: [] })
  const srcRef = useRef<DemoSource | null>(null), prev = useRef<{ keys: Set<string>; ev: Set<string> } | null>(null)

  useEffect(() => { document.documentElement.classList.toggle('dark', dark); save('dark', dark) }, [dark])
  useEffect(() => { const t = setTimeout(() => setSplash(false), 1800); return () => clearTimeout(t) }, [])
  useEffect(() => { // fuente de datos: demo y hardware separados
    prev.current = null; setHist({ papel: [], plastico: [], metal: [], no_reconocido: [] })
    const src = createSource(mode); srcRef.current = src instanceof DemoSource ? src : null
    setSnap(emptySnapshot(mode === 'demo' ? 'demo' : 'hardware'))
    const un = src.subscribe(setSnap); return un
  }, [mode])

  const pct = (c: Cat) => pctFromDistance(snap.bins[c].distanceCm, calib) ?? snap.bins[c].fillPct
  const sys = !snap.online ? 'off' : CATS.some(c => binLevel(pct(c)) === 'crit') ? 'alert' : 'ok'
  const sound1 = () => { if (!sound) return; try { const a = new AudioContext(), o = a.createOscillator(), g = a.createGain(); o.connect(g); g.connect(a.destination)
    o.frequency.value = 660; g.gain.value = 0.05; o.start(); o.frequency.setValueAtTime(880, a.currentTime + .15); o.stop(a.currentTime + .35) } catch { /* sin audio */ } }

  useEffect(() => { // alertas sin repetición + celebración por evento nuevo
    if (snap.kind === 'unconfigured') return
    const keys = new Set<string>(); if (!snap.online && snap.lastSeen) keys.add('off')
    if (snap.online) { CATS.forEach(c => { const l = binLevel(pct(c)); if (l === 'warn' || l === 'crit') keys.add(`bin:${c}:${l}`) }) }
    const evIds = new Set(snap.events.map(e => e.id)), p = prev.current; prev.current = { keys, ev: evIds }
    CATS.forEach(c => { const q = pct(c); if (q != null) setHist(h => ({ ...h, [c]: [...h[c], q].slice(-40) })) })
    if (!p) return
    const add: Alert[] = [], mk = (kind: Alert['kind'], icon: string, title: string, text: string) => add.push({ id: Math.random().toString(36).slice(2) + Date.now(), kind, icon, title, text, ts: Date.now(), read: false })
    keys.forEach(k => { if (p.keys.has(k)) return
      if (k === 'off') mk('crit', '📴', 'Conexión perdida', 'El prototipo dejó de reportar. Los datos mostrados ya no están actualizados.')
      else { const [, c, l] = k.split(':'); mk(l === 'crit' ? 'crit' : 'warn', '🗑️', l === 'crit' ? 'Requiere vaciado' : 'Próximo a llenarse', `Contenedor de ${CAT_INFO[c as Cat].name.toLowerCase()}.`) } })
    if (p.keys.has('off') && !keys.has('off') && snap.online) mk('info', '✅', 'Conexión restablecida', 'El prototipo volvió a reportar datos.')
    snap.events.filter(e => !p.ev.has(e.id)).forEach(e => {
      mk(e.category === 'no_reconocido' ? 'warn' : 'info', CAT_INFO[e.category].icon, e.category === 'no_reconocido' ? 'Residuo no reconocido' : 'Nuevo residuo clasificado', CAT_INFO[e.category].name)
      if (snap.kind === 'demo' || e.stored) { setCeleb({ cat: e.category, stored: e.stored }); sound1() } })
    if (add.length) setAlerts(a => ({ ...a, [mode]: [...add.reverse(), ...a[mode]].slice(0, 200) }))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [snap, calib])

  const myAlerts = alerts[mode], unread = myAlerts.filter(a => !a.read).length
  const demo = srcRef.current as unknown as DemoControls | null
  const nav: [Tab, string, string][] = [['inicio', '🏠', 'Inicio'], ['contenedores', '🗑️', 'Contenedores'], ['stats', '📊', 'Estadísticas'], ['alertas', '🔔', 'Alertas'], ['config', '⚙️', 'Ajustes']]

  if (splash) return <div className="grid h-full place-items-center bg-gradient-to-br from-emerald-500 to-emerald-950 text-white">
    <div className="text-center"><div style={{ animation: 'pop 1s both' }} className="mx-auto w-fit"><Logo size={96} /></div>
      <h1 className="fadeup mt-4 text-4xl font-bold tracking-widest">SELECTA</h1><p className="fadeup text-sm opacity-80">Gestión Inteligente de Residuos</p></div></div>

  const today = new Date().setHours(0, 0, 0, 0)
  const Status = () => <span className={`flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold ${sys === 'ok' ? 'bg-emerald-100 text-emerald-700' : sys === 'alert' ? 'bg-red-100 text-red-700' : 'bg-slate-200 text-slate-600'}`}>
    <i className={`h-2 w-2 rounded-full ${sys === 'ok' ? 'bg-emerald-500' : sys === 'alert' ? 'bg-red-500 blink' : 'bg-slate-400'}`} />{sys === 'ok' ? 'Conectado' : sys === 'alert' ? 'En alerta' : 'Desconectado'}</span>

  return <div className="mx-auto flex h-full max-w-md flex-col bg-gradient-to-b from-emerald-50 to-slate-100 text-slate-800 dark:from-slate-900 dark:to-slate-950 dark:text-slate-100">
    <header className="flex items-center gap-3 px-4 pb-2 pt-[max(env(safe-area-inset-top),12px)]">
      <Logo /><div className="flex-1"><h1 className="font-bold leading-none tracking-wide">SELECTA</h1><p className="text-[11px] opacity-60">Gestión Inteligente de Residuos</p></div>
      <button aria-label="Notificaciones" onClick={() => setTab('alertas')} className="relative text-xl">🔔{unread > 0 && <b className="absolute -right-2 -top-2 rounded-full bg-red-500 px-1.5 text-[10px] text-white">{unread}</b>}</button>
      <button aria-label="Cambiar tema" onClick={() => setDark(!dark)} className="text-xl">{dark ? '☀️' : '🌙'}</button></header>
    {snap.kind === 'demo' && <div className="mx-4 mb-1 rounded-xl bg-amber-100 px-3 py-1 text-center text-xs font-bold text-amber-800">Modo demostración – Datos simulados</div>}

    <main key={tab} className="fadeup flex-1 space-y-4 overflow-y-auto px-4 pb-24 pt-2">
      {snap.kind === 'unconfigured' && <div className="card border-amber-300 text-sm"><b>Modo hardware sin configurar.</b> {snap.error} Cambia a modo demostración en Ajustes o abre el programa de detección.</div>}
      {snap.kind === 'hardware' && snap.error && <div className="card border-red-300 text-sm text-red-600">Error de conexión: {snap.error}</div>}
      {!snap.online && snap.lastSeen && <div className="card border-red-300 text-sm text-red-600">⚠️ Datos desactualizados. Última lectura: {fmt(snap.lastSeen)}. Reintentando automáticamente…</div>}

      {tab === 'inicio' && <>
        <section className="card bg-gradient-to-br from-emerald-600 to-emerald-900 !text-white">
          <div className="flex items-center justify-between"><Status /><span className="text-[11px] opacity-80">Actualizado: {fmt(snap.lastSeen)}</span></div>
          <div className="mt-3 grid grid-cols-2 gap-3 text-center">
            <div><p className="text-3xl font-bold">{snap.events.length}</p><p className="text-xs opacity-80">Residuos procesados</p></div>
            <div><p className="text-3xl font-bold">{CATS.some(c => pct(c) == null) ? '—' : CATS.filter(c => binLevel(pct(c)) !== 'crit').length}/4</p><p className="text-xs opacity-80">Contenedores disponibles</p></div>
            <div><p className="text-sm font-bold">{sys === 'ok' ? 'Operativo' : sys === 'alert' ? 'Requiere atención' : 'Sin conexión'}</p><p className="text-xs opacity-80">Estado del sistema</p></div></div></section>

        <section className="card"><div className="mb-2 flex justify-between"><h2 className="font-bold">① Nivel de llenado</h2><button className="text-xs text-emerald-600" onClick={() => setTab('contenedores')}>Ver detalle →</button></div>
          <div className="grid grid-cols-4 gap-2">{CATS.map(c => <button key={c} onClick={() => { setTab('contenedores'); setSel(c) }} className="flex flex-col items-center gap-1">
            <BinTank cat={c} pct={pct(c)} /><b className="text-sm" style={{ color: COL[binLevel(pct(c))] }}>{pct(c) ?? '—'}{pct(c) != null && '%'}</b></button>)}</div></section>

        <section className="card"><h2 className="mb-2 font-bold">② Clasificación inteligente</h2><Pipeline stage={snap.stage} mode={snap.kind} />
          {(() => { const l = snap.events[snap.events.length - 1]; return <p className="mt-3 rounded-2xl bg-emerald-50 p-3 text-sm dark:bg-slate-700">{l ? <>Último: <b>{CAT_INFO[l.category].icon} {CAT_INFO[l.category].name}</b> · destino previsto: {CAT_INFO[l.category].label.toLowerCase()} · {fmt(l.ts)}</> : 'Sin clasificaciones registradas.'}</p> })()}</section>


        <section className="card overflow-hidden bg-gradient-to-br from-slate-900 to-emerald-900 !text-white" id="next">
          <span className="rounded-full bg-emerald-400 px-2 py-0.5 text-[10px] font-bold text-emerald-950">PRÓXIMAMENTE</span>
          <div className="mt-2 flex items-center gap-3"><span className="blink text-4xl">⚖️</span><div><p className="text-[10px] tracking-widest text-emerald-300">PRÓXIMA ACTUALIZACIÓN DEL HARDWARE</p><h3 className="text-lg font-bold">Módulo inteligente de pesaje</h3></div></div>
          <Next /></section>
        <section className="card border-emerald-300"><p className="text-xs font-bold text-emerald-600">PRÓXIMAMENTE</p><h3 className="font-bold">Monitoreo de humo y gases</h3><p className="mt-2 text-sm">Se incorporará un sensor para el monitoreo preventivo de condiciones ambientales y la generación de alertas. Actualmente no está implementado.</p></section>
      </>}

      {tab === 'contenedores' && <>
        {CATS.map(c => { const p = pct(c), l = binLevel(p), b = snap.bins[c]; return <button key={c} onClick={() => setSel(c)} className={`card flex w-full items-center gap-4 text-left ${l === 'crit' ? 'border-red-400 pulse-red' : ''}`}>
          <BinTank cat={c} pct={p} /><div className="flex-1"><h3 className="font-bold">{CAT_INFO[c].icon} {CAT_INFO[c].name} <span className="text-xs opacity-50">({CAT_INFO[c].label})</span></h3>
            <div className="my-2 h-2 rounded-full bg-slate-200 dark:bg-slate-700"><div className="h-2 rounded-full transition-all duration-1000" style={{ width: (p ?? 0) + '%', background: COL[l] }} /></div>
            <p className="text-sm"><b style={{ color: COL[l] }}>{p ?? '—'}{p != null && '%'}</b> · {l === 'ok' ? 'Capacidad disponible' : l === 'warn' ? 'Próximo a llenarse' : l === 'crit' ? 'Requiere vaciado' : 'Sin datos'}</p>
            <p className="text-xs opacity-60">Distancia: {b.distanceCm ?? '—'} cm · {fmt(b.ts)}</p></div></button> })}
        <p className="text-center text-xs opacity-50">Toca un contenedor para ver el detalle.</p></>}

      {tab === 'stats' && <Stats snap={snap} binHist={hist} calib={calib} admin={snap.admin} alerts={myAlerts} />}

      {tab === 'alertas' && <AlertsView list={myAlerts} setList={l => setAlerts(a => ({ ...a, [mode]: l }))} info={info} />}

      {tab === 'config' && <Settings {...{ dark, setDark, sound, setSound, info, setInfo, mode, setMode, snap, calib, setCalib, demo, setCeleb }} />}
    </main>

    <nav className="fixed inset-x-0 bottom-0 z-40 mx-auto flex max-w-md justify-around border-t border-emerald-100 bg-white/90 pb-[max(env(safe-area-inset-bottom),8px)] pt-2 backdrop-blur dark:border-slate-700 dark:bg-slate-900/90">
      {nav.map(([id, ic, lb]) => <button key={id} onClick={() => setTab(id)} aria-current={tab === id} className={`flex flex-col items-center text-[10px] transition ${tab === id ? 'font-bold text-emerald-600 scale-110' : 'opacity-60'}`}>
        <span className={`rounded-full px-3 py-0.5 text-xl transition ${tab === id ? 'bg-emerald-100 dark:bg-emerald-900' : ''}`}>{ic}</span>{lb}</button>)}</nav>

    {sel && <BinDetail cat={sel} pct={pct(sel)} bin={snap.bins[sel]} h={hist[sel]} alerts={myAlerts.filter(a => a.text.toLowerCase().includes(CAT_INFO[sel].name.toLowerCase()) && a.icon === '🗑️')} onClose={() => setSel(null)} calib={calib} />}
    {celeb && <Celebration cat={celeb.cat} stored={celeb.stored} demo={snap.kind === 'demo'} count={snap.events.length} onClose={() => setCeleb(null)} />}
  </div>
}

function Next() {
  const [open, setOpen] = useState(false)
  return <div className="mt-3 space-y-2 text-sm">
    <p>SELECTA continúa evolucionando hacia una gestión de residuos más precisa, eficiente y sostenible. Nuestra próxima actualización contempla la incorporación de un módulo inteligente de pesaje mediante una celda de carga y un sistema de adquisición de datos de alta precisión.</p>
    <p>Esta nueva funcionalidad permitirá complementar la clasificación automática con el registro de la masa de los residuos, ampliar las estadísticas ambientales y generar indicadores cuantitativos que contribuyan a una mejor gestión del reciclaje y al aprovechamiento responsable de los recursos.</p>
    <p>La integración de este módulo representa un nuevo paso hacia la optimización del sistema, fortaleciendo la capacidad de monitoreo y el potencial de SELECTA como una solución tecnológica orientada a la economía circular.</p>
    <p className="font-semibold text-emerald-300">«Seguimos innovando para construir un futuro más inteligente, circular y sostenible».</p>
    <button className="btn w-full" onClick={() => setOpen(!open)}>Conoce nuestra próxima innovación</button>
    {open && <ul className="fadeup list-disc space-y-1 pl-5"><li>Registro de la masa de los residuos.</li><li>Estadísticas por categoría de material.</li><li>Mayor precisión en los indicadores ambientales.</li><li>Optimización del monitoreo.</li><li>Ampliación de las funcionalidades del prototipo.</li></ul>}</div>
}

function BinDetail({ cat, pct, bin, h, alerts, onClose, calib }: { cat: Cat; pct: number | null; bin: Snapshot['bins'][Cat]; h: number[]; alerts: Alert[]; onClose: () => void; calib: Calib }) {
  const [rg, setRg] = useState<'dia' | 'sem' | 'mes'>('dia')
  return <div className="fixed inset-0 z-50 flex items-end bg-black/50" onClick={onClose}><div onClick={e => e.stopPropagation()} className="fadeup mx-auto max-h-[90%] w-full max-w-md space-y-3 overflow-y-auto rounded-t-3xl bg-white p-5 dark:bg-slate-900">
    <div className="flex justify-between"><h2 className="text-lg font-bold">{CAT_INFO[cat].icon} {CAT_INFO[cat].name}</h2><button aria-label="Cerrar" onClick={onClose}>✕</button></div>
    <div className="flex items-center justify-around"><Gauge value={pct} color={COL[binLevel(pct)]} label="Llenado" size={130} />
      <div className="text-sm"><p>Distancia: <b>{bin.distanceCm ?? '—'} cm</b></p><p>Disponible: <b>{pct == null ? '—' : 100 - pct + '%'}</b></p><p className="text-xs opacity-60">Vacío {calib.empty} cm · Lleno {calib.full} cm</p><p className="text-xs opacity-60">{fmt(bin.ts)}</p></div></div>
    <div className="flex gap-2">{(['dia', 'sem', 'mes'] as const).map(r => <button key={r} onClick={() => setRg(r)} className={rg === r ? 'btn' : 'btn2'}>{r === 'dia' ? 'Diario' : r === 'sem' ? 'Semanal' : 'Mensual'}</button>)}</div>
    <LineChart data={h} max={100} /><p className="text-[11px] opacity-50">Evolución de la sesión actual. El historial persistente diario/semanal/mensual se alimenta de <code>/history</code> (ver README) — filtro {rg} pendiente de datos reales.</p>
    <h3 className="font-semibold">Historial de alertas</h3>{alerts.length ? alerts.slice(0, 8).map(a => <p key={a.id} className="text-sm">{a.title} · <span className="opacity-60">{fmt(a.ts)}</span></p>) : <p className="text-sm opacity-50">Sin alertas.</p>}</div></div>
}

function Stats({ snap, binHist, calib, alerts }: { snap: Snapshot; binHist: Record<Cat, number[]>; calib: Calib; admin: boolean; alerts: Alert[] }) {
  const [r, setR] = useState<'hoy' | '7' | '30' | 'custom'>('7'); const [from, setFrom] = useState(''), [to, setTo] = useState(''), [selCat, setSelCat] = useState<Cat | null>(null)
  const now = Date.now(), t0 = new Date().setHours(0, 0, 0, 0)
  const [a, b] = r === 'hoy' ? [t0, now] : r === '7' ? [now - 7 * 864e5, now] : r === '30' ? [now - 30 * 864e5, now] : [from ? +new Date(from) : 0, to ? +new Date(to) + 864e5 : now]
  const ev = snap.events.filter(e => e.ts >= a && e.ts <= b)
  const cnt = Object.fromEntries(CATS.map(c => [c, ev.filter(e => e.category === c).length])) as Record<Cat, number>
  const tot = ev.length, top = CATS.reduce((m, c) => (cnt[c] > cnt[m] ? c : m), CATS[0])
  let acc = 0; const conic = tot ? CATS.map(c => { const s = acc; acc += (cnt[c] / tot) * 100; return `${CAT_INFO[c].color} ${s}% ${acc}%` }).join(',') : '#e2e8f0 0 100%'
  const nb = r === 'hoy' ? 24 : r === '7' ? 7 : r === '30' ? 30 : 14, span = (b - a) / nb
  const bars = Array.from({ length: nb }, (_, i) => ev.filter(e => e.ts >= a + i * span && e.ts < a + (i + 1) * span).length), mx = Math.max(...bars, 1)
  const binAlerts = alerts.filter(x => x.icon === '🗑️').length
  const csv = () => { const rows = ['id,categoria,timestamp_iso,almacenado', ...snap.events.map(e => `${e.id},${e.category},${new Date(e.ts).toISOString()},${e.stored}`)]
    const u = URL.createObjectURL(new Blob([rows.join('\n')], { type: 'text/csv' })); Object.assign(document.createElement('a'), { href: u, download: `selecta-${snap.kind}.csv` }).click(); URL.revokeObjectURL(u) }
  return <>
    <div className="flex flex-wrap gap-2">{([['hoy', 'Hoy'], ['7', '7 días'], ['30', '30 días'], ['custom', 'Rango']] as const).map(([k, l]) => <button key={k} onClick={() => setR(k)} className={r === k ? 'btn' : 'btn2'}>{l}</button>)}</div>
    {r === 'custom' && <div className="flex gap-2"><input type="date" value={from} onChange={e => setFrom(e.target.value)} className="card !p-2 flex-1" /><input type="date" value={to} onChange={e => setTo(e.target.value)} className="card !p-2 flex-1" /></div>}
    <div className="grid grid-cols-2 gap-3"><div className="card text-center"><p className="text-3xl font-bold text-emerald-600">{tot}</p><p className="text-xs">Clasificados (periodo)</p></div>
      <div className="card text-center"><p className="text-3xl font-bold text-emerald-600">{snap.events.filter(e => e.ts >= t0).length}</p><p className="text-xs">Hoy</p></div>
      <div className="card text-center"><p className="text-lg font-bold">{tot ? CAT_INFO[top].icon + ' ' + CAT_INFO[top].name : '—'}</p><p className="text-xs">Más frecuente</p></div>
      <div className="card text-center"><p className="text-3xl font-bold text-amber-500">{binAlerts}</p><p className="text-xs">Alertas de llenado (sesión)</p></div></div>
    <div className="card"><h3 className="mb-3 font-bold">Distribución por tipo</h3><div className="flex items-center gap-4">
      <div className="h-28 w-28 shrink-0 rounded-full transition-all" style={{ background: `conic-gradient(${conic})`, WebkitMask: 'radial-gradient(circle 32px,#0000 98%,#000)', mask: 'radial-gradient(circle 32px,#0000 98%,#000)' }} />
      <div className="flex-1 space-y-1 text-sm">{CATS.map(c => <button key={c} onClick={() => setSelCat(selCat === c ? null : c)} className={`flex w-full justify-between rounded-lg px-2 ${selCat === c ? 'bg-emerald-100 dark:bg-slate-700' : ''}`}><span><i className="mr-1 inline-block h-2.5 w-2.5 rounded-full" style={{ background: CAT_INFO[c].color }} />{CAT_INFO[c].name}</span><b>{cnt[c]} · {tot ? Math.round((cnt[c] / tot) * 100) : 0}%</b></button>)}</div></div></div>
    <div className="card"><h3 className="mb-2 font-bold">Actividad {r === 'hoy' ? 'por hora' : 'por día'}</h3><div className="flex h-28 items-end gap-0.5">{bars.map((v, i) => <div key={i} title={String(v)} className="flex-1 rounded-t bg-emerald-500 transition-all duration-700" style={{ height: (v / mx) * 100 + '%', minHeight: 2 }} />)}</div></div>
    <div className="card"><h3 className="mb-2 font-bold">Llenado de contenedores (sesión)</h3>{CATS.map(c => <div key={c} className="mb-2"><p className="text-xs">{CAT_INFO[c].name}</p><LineChart data={binHist[c]} color={CAT_INFO[c].color === '#cbd5e1' ? '#64748b' : CAT_INFO[c].color} max={100} /></div>)}</div>
    <div className="card"><h3 className="mb-2 font-bold">Registro de eventos</h3><ul className="max-h-48 space-y-1 overflow-y-auto text-sm">{[...snap.events].reverse().slice(0, 40).map(e => <li key={e.id}>{CAT_INFO[e.category].icon} {CAT_INFO[e.category].name} <span className="opacity-50">· {fmt(e.ts)}</span></li>)}{!snap.events.length && <li className="opacity-50">Sin eventos.</li>}</ul></div>
    <button className="btn w-full" onClick={csv}>⬇ Exportar CSV</button><span className="hidden">{calib.empty}</span></>
}

function AlertsView({ list, setList, info }: { list: Alert[]; setList: (l: Alert[]) => void; info: boolean }) {
  const [f, setF] = useState<'all' | Alert['kind']>('all')
  const shown = list.filter(a => (f === 'all' || a.kind === f) && (info || a.kind !== 'info'))
  const C = { info: 'border-emerald-300', warn: 'border-amber-400', crit: 'border-red-500' }
  return <>
    <div className="flex flex-wrap gap-2">{([['all', 'Todas'], ['crit', 'Críticas'], ['warn', 'Avisos'], ['info', 'Info']] as const).map(([k, l]) => <button key={k} onClick={() => setF(k)} className={f === k ? 'btn' : 'btn2'}>{l}</button>)}
      <button className="btn2 ml-auto" onClick={() => setList(list.map(a => ({ ...a, read: true })))}>Marcar todas</button></div>
    {shown.map(a => <button key={a.id} onClick={() => setList(list.map(x => (x.id === a.id ? { ...x, read: true } : x)))} className={`card flex w-full gap-3 border-l-8 text-left ${C[a.kind]} ${a.read ? 'opacity-60' : ''}`}>
      <span className="text-2xl">{a.icon}</span><div><p className="font-bold">{a.title} {!a.read && <i className="ml-1 inline-block h-2 w-2 rounded-full bg-red-500" />}</p><p className="text-sm">{a.text}</p>
        <p className="text-[11px] opacity-60">{fmt(a.ts)} · prioridad {a.kind === 'crit' ? 'alta' : a.kind === 'warn' ? 'media' : 'baja'}</p></div></button>)}
    {!shown.length && <p className="py-10 text-center opacity-50">Sin notificaciones.</p>}</>
}

function Settings(p: { dark: boolean; setDark: (v: boolean) => void; sound: boolean; setSound: (v: boolean) => void; info: boolean; setInfo: (v: boolean) => void; mode: Mode; setMode: (m: Mode) => void; snap: Snapshot; calib: Calib; setCalib: (c: Calib) => void; demo: DemoControls | null; setCeleb: (c: { cat: Cat; stored: boolean } | null) => void }) {
  const { snap, calib } = p
  const [localUrl, setLocalUrl] = useState('')
  useEffect(() => { fetch('/api/selecta/url').then(r => r.json()).then(x => setLocalUrl(x.url || '')).catch(() => {}) }, [])
  const url = (import.meta.env.VITE_PUBLIC_URL as string) || localUrl
  const qr = useRef<HTMLCanvasElement>(null); const [type, setType] = useState<Cat>('papel'); const [msg, setMsg] = useState('')
  useEffect(() => { if (url && qr.current) QRCode.toCanvas(qr.current, url, { width: 220, margin: 2, errorCorrectionLevel: 'H', color: { dark: '#064e3b', light: '#ecfdf5' } }) }, [url])
  const T = ({ v, on, l }: { v: boolean; on: (v: boolean) => void; l: string }) => <label className="flex items-center justify-between py-2"><span>{l}</span><input type="checkbox" className="h-5 w-10 accent-emerald-600" checked={v} onChange={e => on(e.target.checked)} /></label>
  const num = (k: keyof Calib, l: string) => <label className="text-xs">{l}<input type="number" value={calib[k]} onChange={e => { const c = { ...calib, [k]: +e.target.value }; p.setCalib(c); save('calib', c) }} className="card !p-2 mt-1 w-full" /></label>
  const share = async () => { const u = url || location.href; try { navigator.share ? await navigator.share({ title: 'SELECTA', text: SLOGAN, url: u }) : (await navigator.clipboard.writeText(u), setMsg('Enlace copiado')) } catch { /* cancelado */ } }
  const D = p.demo
  return <>
    <div className="card"><h3 className="font-bold">Preferencias</h3><T v={p.dark} on={p.setDark} l="Modo oscuro" /><T v={p.sound} on={v => { p.setSound(v); save('sound', v) }} l="Sonido de confirmación" /><T v={p.info} on={v => { p.setInfo(v); save('info', v) }} l="Avisos informativos" /></div>
    <div className="card"><h3 className="font-bold">Conexión</h3>
      <p className="text-sm">Fuente: <b>{p.mode === 'demo' ? 'Demostración (simulada)' : 'Hardware real (conexión local)'}</b></p>
      <p className="text-sm">Navegador ↔ programa Python: {snap.link ? 'sí' : 'no'} · Prototipo ESP32: {snap.online ? 'reportando' : 'sin datos recientes'}</p><p className="text-sm">Última sincronización: {fmt(snap.lastSeen)}</p>
      <div className="mt-2 flex gap-2"><button className={p.mode === 'demo' ? 'btn' : 'btn2'} onClick={() => { p.setMode('demo'); save('mode', 'demo') }}>Modo demostración</button><button className={p.mode === 'hardware' ? 'btn' : 'btn2'} onClick={() => { p.setMode('hardware'); save('mode', 'hardware') }}>Hardware real</button></div></div>

    {D && <div className="card border-amber-300"><h3 className="font-bold">🧪 Panel de simulación</h3><p className="mb-2 text-xs opacity-60">Modo demostración – Datos simulados</p>
      <div className="flex gap-2"><select value={type} onChange={e => setType(e.target.value as Cat)} className="card !p-2 flex-1">{CATS.map(c => <option key={c} value={c}>{CAT_INFO[c].name}</option>)}</select><button className="btn" onClick={() => D.classify(type)}>Clasificar</button></div>
      {CATS.map(c => <label key={c} className="mt-2 block text-xs">{CAT_INFO[c].name} · {snap.bins[c].fillPct ?? 0}%<input type="range" min={0} max={100} value={snap.bins[c].fillPct ?? 0} onChange={e => D.setFill(c, +e.target.value)} className="w-full accent-emerald-600" /></label>)}
      <div className="mt-3 grid grid-cols-2 gap-2"><button className="btn2" onClick={() => D.setFill(type, 78)}>Casi lleno (78%)</button><button className="btn2" onClick={() => D.setFill(type, 95)}>Lleno (95%)</button>
        <button className="btn2" onClick={() => D.setOnline(false)}>Perder conexión</button><button className="btn2" onClick={() => D.setOnline(true)}>Restablecer conexión</button><button className="btn2" onClick={() => D.reset()}>Reiniciar demo</button></div></div>}

    {snap.admin ? <div className="card"><h3 className="font-bold">🔧 Administración</h3><p className="mb-2 text-xs opacity-60">{p.mode === 'demo' ? 'Acceso admin simulado en demostración.' : 'Sesión con permisos de administrador.'}</p>
      <div className="grid grid-cols-2 gap-2">{num('empty', 'Distancia vacío (cm)')}{num('full', 'Distancia lleno (cm)')}</div>
      <p className="mt-2 text-xs opacity-60">Conexión local mediante el programa Python. La calibración se guarda en este dispositivo.</p></div>
      : <p className="text-center text-xs opacity-50">Configuración técnica restringida a administradores. Acceso de solo lectura.</p>}

    <div className="card text-center"><h3 className="font-bold">Conecta con SELECTA</h3><p className="font-semibold text-emerald-600">Escanea, conecta y sé parte del cambio.</p>
      {url ? <div className="relative mx-auto my-3 w-fit"><canvas ref={qr} className="rounded-2xl" /><div className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-xl bg-white p-1"><Logo size={36} /></div></div>
        : <p className="my-3 rounded-xl bg-amber-50 p-3 text-sm text-amber-800">QR no disponible: abre la aplicación con el servidor local o configura VITE_PUBLIC_URL.</p>}
      <>{url && <p className="my-2 break-all text-xs opacity-70">{url}</p>}</>
      <p className="text-xs">Descubre cómo la inteligencia artificial y la tecnología pueden transformar la gestión de los residuos. Escanea el código QR y monitorea SELECTA directamente desde tu dispositivo móvil.</p>
      <div className="mt-3 flex flex-wrap justify-center gap-2"><button className="btn2" disabled={!url} onClick={() => { if (navigator.clipboard) navigator.clipboard.writeText(url).then(() => setMsg('Enlace copiado')).catch(() => setMsg('Copia manualmente el enlace mostrado.')); else setMsg('Copia manualmente el enlace mostrado.') }}>Copiar enlace</button><button className="btn2" onClick={share}>Compartir</button>
        <button className="btn" disabled={!url} onClick={async () => { const c = document.createElement('canvas'); await QRCode.toCanvas(c, url, { width: 1200, margin: 3, errorCorrectionLevel: 'H', color: { dark: '#064e3b', light: '#ffffff' } })
          Object.assign(document.createElement('a'), { href: c.toDataURL('image/png'), download: 'selecta-qr.png' }).click() }}>Descargar PNG</button></div>
      {msg && <p className="mt-1 text-xs text-emerald-600">{msg}</p>}
      <p className="mt-3 text-left text-xs opacity-70"><b>Instalar:</b> Android (Chrome): menú ⋮ → «Instalar aplicación». iPhone (Safari): Compartir → «Añadir a pantalla de inicio».</p></div>

    <div className="card text-sm"><h3 className="font-bold">Acerca de SELECTA</h3><p className="mt-1">SELECTA es un prototipo inteligente de clasificación automática de residuos sólidos que integra inteligencia artificial, sensores electrónicos y mecanismos automatizados para facilitar la separación de materiales y promover una gestión ambiental responsable.</p>
      <p className="mt-2">Mediante su plataforma digital de monitoreo, SELECTA permite visualizar en tiempo real el estado de los contenedores, las actividades de clasificación, fortaleciendo la integración entre el hardware y el software.</p>
      <p className="mt-2 font-bold">Desarrollado por el Equipo 08 – Proyecto universitario de ingeniería.</p><p className="mt-1 text-xs italic opacity-60">«{SLOGAN}».</p></div></>
}
