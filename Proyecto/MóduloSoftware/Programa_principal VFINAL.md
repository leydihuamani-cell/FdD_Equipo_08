# Programa principal – VFINAL

## Código fuente integrado de SELECTA

Esta versión reúne las funciones descritas en [V1.0](./Programa_principal%20V1.0.md), [V2.0](./Programa_principal%20V2.0.md) y [V3.0](./Programa_principal%20V3.0.md), además del monitoreo web. Es el paquete integrado recuperado, no una reconstrucción del firmware instalado.

| Archivo | Función |
|---|---|
| [interfazMateriales.py](./Source%20code/deteccionMateriales/interfazMateriales.py) | Interfaz Tkinter, detección YOLO y coordinación del proceso. |
| [controlESP32.py](./Source%20code/deteccionMateriales/controlESP32.py) | Comunicación TCP con el ESP32 principal (puerto 3333). |
| [fuenteVideo.py](./Source%20code/deteccionMateriales/fuenteVideo.py) | Recepción del flujo MJPEG de la ESP32-CAM. |
| [clasificadorESP32.ino](./Source%20code/deteccionMateriales/esp32/clasificadorESP32/clasificadorESP32.ino) | Lógica de sensores, servomotores y LCD I2C. |
| [esp32cam_envioIP.ino](./Source%20code/deteccionMateriales/esp32cam_envioIP/esp32cam_envioIP.ino) | Firmware de transmisión de video. |
| [best_materiales.pt](./Source%20code/deteccionMateriales/best_materiales.pt) | Modelo YOLO inicial incluido. |
| [best_v2.pt](./Source%20code/deteccionMateriales/best_v2.pt) | Segundo modelo incluido. |
| [selecta_web.py](./Source%20code/deteccionMateriales/selecta_web.py) | Puente HTTP local de solo lectura. |
| [configuracion.json](./Source%20code/deteccionMateriales/configuracion.json) | Parámetros de clasificación y calibración recuperados. |
| [requirements.txt](./Source%20code/deteccionMateriales/requirements.txt) | Dependencias de Python del paquete. |
| [clasificados.csv](./Evidencias%20de%20pruebas/clasificados.csv) | Registro incluido de reconocimientos, no de depósitos físicos verificados. |

## Incorporación del monitoreo web

El programa Python registra las decisiones `PASO` en `Monitor.decision`. El servicio HTTP local escucha en `127.0.0.1:8765`; la interfaz React consulta los datos mediante el proxy de Vite. Fragmento original del servicio web:

```typescript
        const r = await fetch('/api/selecta/snapshot', { cache: 'no-store', signal: AbortSignal.timeout(2500) })
        if (!r.ok) throw new Error('Sin conexión')
        const x = await r.json()
        s = {...s, link:true, online:x.online === true, lastSeen:x.lastSeen, events:x.events, error:undefined}
```

[Documentación y acceso de la aplicación web](./URL%20APP%20WEB%20VFINAL.md).

## Secuencia de operación

1. La cámara transmite video a la computadora a través de WiFi.
2. Python procesa los cuadros con YOLO y confirma la categoría del material.
3. El resultado se comunica al ESP32 mediante TCP.
4. El firmware programa la compuerta correspondiente. El IR y los sensores inductivo y capacitivos intervienen en la lógica de respaldo cuando la cámara no reconoce el residuo.
5. La pantalla LCD muestra el estado del sistema. Los mensajes PASO se registran en el puente de monitoreo.
6. La app web consulta los eventos mediante el proxy local de Vite.

## Ejecución local

Con los microcontroladores ya configurados y conectados a la misma red de confianza que la computadora, abrir una terminal en `Source code/deteccionMateriales`:

```bash
python -m pip install -r requirements.txt
python interfazMateriales.py
```

Usar el entorno Python que funcionaba en el equipo si las dependencias no se pueden resolver. Actualizar las direcciones IP desde la interfaz según la red actual. No cargar los sketches nuevamente sin comprobar los pines, la alimentación y las credenciales locales. Los sketches recuperados contienen marcadores para WiFi, no la contraseña real.

## Alcance de la verificación

Se conserva el código original. No se ha comprobado en esta revisión la compilación Arduino, la instalación de todas las dependencias, la exactitud de las clasificaciones ni el funcionamiento físico. El firmware incluido no publica lecturas de llenado, humo ni pesaje. El conteo de decisiones no equivale a una confirmación física de almacenamiento.
