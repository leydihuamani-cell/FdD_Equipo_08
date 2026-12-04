# SELECTA – Gestión Inteligente de Residuos
*«Separa hoy, transforma el mañana».* PWA de **monitoreo** (React + TypeScript + Vite + Tailwind + Firebase Realtime DB).
La app es solo lectura: **no controla servos, cinta ni actuadores**.

## Estado de verificación (honesto)
- Código escrito pero **NO compilado ni ejecutado** en el entorno donde se generó (sin acceso a npm). Ejecuta `npm install && npm run build` y corrige cualquier error de tipos que aparezca.
- **No probado** con Firebase real, ESP32, ESP32-CAM ni hardware. El contrato JSON es **provisional** hasta revisar tu firmware.
- No incluido en esta entrega: iconos PNG para iOS (usa `npx pwa-asset-generator public/icon.svg public`), filtros históricos diario/semanal/mensual persistentes por contenedor (hoy el gráfico por contenedor es de la sesión; ver `/history`), reglas/claims de administrador desplegados.

## Ejecutar
```bash
npm install
cp .env.example .env     # sin .env, el modo "Hardware real" avisa que no está configurado
npm run dev              # http://localhost:5173 (y por LAN para el celular)
npm run build            # genera dist/
```
Arranca en **Modo demostración – Datos simulados** (Ajustes → Panel de simulación). Los datos demo nunca se mezclan con los reales (fuente, alertas e historial separados).

## Firebase
1. Crea proyecto → Realtime Database → Authentication: habilita **Anónimo** (visitantes, solo lectura).
2. Copia la config web a `.env` (`VITE_FIREBASE_*`). Sin secretos de cuenta de servicio en el frontend.
3. Pega `database.rules.json` en Realtime Database → Reglas (lectura: autenticados; escritura: solo claim `device`; config: claim `admin`). Sin escritura pública.
4. Claims `device` / `admin`: asígnalos con Firebase Admin SDK (script local, fuera del repo):
   `admin.auth().setCustomUserClaims(uid, { device: true })`. El ESP32 se autentica con su propia cuenta (email/clave) vía REST `signInWithPassword`.

## Contrato JSON provisional (raíz `selecta/v1`)
| Ruta | Contenido | Unidad |
|---|---|---|
| `device/lastSeen` | ms epoch UTC del último dato (reloj NTP del ESP32) | ms |
| `bins/{papel\|plastico\|metal\|no_reconocido}` | `{ distance_cm, fill_pct?, ts }` | cm, %, ms |
| `gas` | `{ adc, ts }` ADC crudo 0–4095 (no ppm) | ADC |
| `process/stage` | `deteccion\|identificacion\|transporte\|separacion\|almacenamiento` (solo etapas verificadas) | texto |
| `events/{id}` | `{ category, ts, stored }` | ms; `stored=true` solo si el firmware confirma almacenamiento |
| `history/...` | lecturas periódicas para históricos (por definir) | — |

Ejemplo de evento: `PUT events/E-20261202-000123 {"category":"plastico","ts":1796200000000,"stored":true}`

- **Sin duplicados:** la clave `events/{id}` es el ID único (contador persistente + fecha); la regla `!data.exists()` impide sobrescribir; la app deduplica por ID.
- **Historial:** `events` se conserva (la app lee los últimos 200); `history` para series de llenado/gas (p. ej. 1 muestra/min).
- **Datos obsoletos:** si `now - device/lastSeen > VITE_STALE_SECONDS` la app muestra "Desconectado", conserva la última lectura y avisa. La conexión del navegador a Firebase ≠ prototipo conectado.
- Falta un dato → se escribe `null`/se omite; la UI muestra «—».
- % de llenado: la app lo calcula con `distance_cm` y la calibración (vacío/lleno) de Ajustes; `fill_pct` es respaldo.

## Integrar el firmware (Arduino IDE)
Revisa primero tu firmware existente; no lo reemplaces. Agrega solo la publicación (Firebase-ESP-Client o HTTPS REST): lecturas de 4 HC-SR04, ADC del sensor MQ, y un `events/{id}` al finalizar cada clasificación. No toques el código de servos/cinta.

## Publicar (HTTPS) y QR
```bash
npm i -g firebase-tools && firebase login
firebase init hosting   # public: dist, SPA: sí
npm run build && firebase deploy
```
Pon la URL final en `VITE_PUBLIC_URL`, vuelve a compilar/desplegar: Ajustes → «Conecta con SELECTA» genera el QR real y permite descargar PNG 1200 px. Sin URL, la app indica que el QR estará disponible tras publicar.

## Estructura
`src/types.ts` (contrato y tipos) · `src/services/demo.ts` y `firebase.ts` (interfaz común `DataSource`) · `src/App.tsx` (pantallas) · `public/` (manifest, Service Worker, icono).

## Pendiente / próxima actualización
Módulo de pesaje (celda de carga): solo tarjeta «Próximamente», sin datos de peso.

## Integración local actualizada
Consulta [Guía rápida](../../README.md#puesta-en-marcha). El modo hardware usa el puente HTTP Python local, no Firebase. Las instrucciones Firebase anteriores son referencia histórica.
