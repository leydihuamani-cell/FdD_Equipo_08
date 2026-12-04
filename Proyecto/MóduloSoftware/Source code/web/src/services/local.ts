import { DataSource, Snapshot, emptySnapshot } from '../types'
export class LocalSource implements DataSource {
  subscribe(cb: (s: Snapshot) => void) {
    let s = emptySnapshot('hardware'), active = true, busy = false
    const tick = async () => {
      if (busy || !active) return
      busy = true
      try {
        const r = await fetch('/api/selecta/snapshot', { cache: 'no-store', signal: AbortSignal.timeout(2500) })
        if (!r.ok) throw new Error('Sin conexión')
        const x = await r.json()
        s = {...s, link:true, online:x.online === true, lastSeen:x.lastSeen, events:x.events, error:undefined}
      } catch { s = {...s, link:false, online:false, error:'Abre interfazMateriales.py en la computadora.'} }
      finally { busy = false; if (active) cb(s) }
    }
    void tick(); const t = window.setInterval(tick,1000)
    return () => { active = false; clearInterval(t) }
  }
}
