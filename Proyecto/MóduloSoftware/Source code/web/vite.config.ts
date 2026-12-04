import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { networkInterfaces } from 'node:os'
export default defineConfig({ plugins: [react(), { name: 'selecta-local-url', configureServer(server) {
  server.middlewares.use('/api/selecta/url', (req, res) => {
    const host = req.headers.host || 'localhost:5173'
    const ips = Object.values(networkInterfaces()).flat().filter(i => i && !i.internal && i.family === 'IPv4')
    const ip = ips.find(i => i?.address.startsWith('172.23.186.'))?.address || (ips.length === 1 ? ips[0]?.address : undefined)
    const port = host.split(':')[1] || '5173'
    const url = /^(localhost|127\.0\.0\.1)(:|$)/.test(host) ? (ip ? `http://${ip}:${port}/` : '') : `http://${host}/`
    res.setHeader('Content-Type','application/json'); res.end(JSON.stringify({url}))
  })
}}], server:{proxy:{'/api/selecta/snapshot':{target:'http://127.0.0.1:8765',rewrite:()=>'/snapshot'}}} })
