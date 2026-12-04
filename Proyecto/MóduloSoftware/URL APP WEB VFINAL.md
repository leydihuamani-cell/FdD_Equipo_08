# Interfaz Web de Monitoreo – Versión Final (SELECTA)

## Enlace de acceso

- **Dashboard web (acceso local):** [http://localhost:5173](http://localhost:5173), cuando el servidor Vite se encuentra en ejecución en ese puerto.
- **Acceso desde celular:** utilizar la dirección Network mostrada por Vite o el código QR generado en Ajustes, conectado a la misma red de confianza.
- **Código fuente:** [Aplicación web SELECTA](./Source%20code/web/).

No se dispone de una URL pública permanente confirmada.

## Características de la versión final

- **Monitoreo en tiempo real:** consulta de eventos de clasificación y estado de conexión mediante el puente HTTP local de Python.
- **Vistas integradas:** panel general, categorías de papel/cartón, plástico, metal y no reconocido, registro de eventos, estadísticas de la sesión y ajustes.
- **Interfaz adaptable:** aplicación web progresiva desarrollada con React, TypeScript y Vite, con modo claro y oscuro.
- **Acceso móvil:** generación de un código QR local cuando se identifica la dirección de red.
- **Modo demostración:** visualización de datos simulados, diferenciados del modo hardware real.
- **Seguridad de control:** la aplicación consulta los eventos; no envía órdenes a los actuadores.

El código actual no recibe telemetría real de llenado, humo ni pesaje. Los eventos de clasificación no certifican el depósito físico del residuo.

## Puesta en marcha

Con `interfazMateriales.py` y su puente local activos, abrir otra terminal en `Source code/web` y ejecutar:

```bash
npm install
npm run build
npm run dev -- --host 0.0.0.0
```

Abrir la dirección indicada por Vite y seleccionar **Hardware real** en Ajustes. En Windows se puede utilizar `npm.cmd` si PowerShell bloquea npm.

[Guía de la aplicación](./Source%20code/web/README.md).
