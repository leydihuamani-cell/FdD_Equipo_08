# Módulo Software – SELECTA

Equipo 08 | Fundamentos de Diseño | Universidad Peruana Cayetano Heredia

El software integra la recepción de video, el reconocimiento de materiales, la comunicación con el microcontrolador y una interfaz web de monitoreo. Esta documentación corresponde al paquete de software integrado recuperado por el equipo; no acredita por sí sola la validación física de todas las funciones.

## Versiones

| Versión | Programa principal | Interfaz de usuario |
|---|---|---|
| V1.0 | [Registro histórico](./Programa_principal%20V1.0.md) | [Registro histórico](./URL%20MIT%20APP%20V1.0.md) |
| V2.0 | [Registro histórico](./Programa_principal%20V2.0.md) | [Registro histórico](./URL%20MIT%20APP%20V2.0.md) |
| V3.0 | [Registro histórico](./Programa_principal%20V3.0.md) | [Registro histórico](./URL%20MIT%20APP%20V3.0.md) |
| VFINAL | [Código integrado](./Programa_principal%20VFINAL.md) | [Aplicación web](./URL%20MIT%20APP%20VFINAL.md) |

Las copias independientes de V1.0, V2.0 y V3.0 no están disponibles en los archivos revisados. Se mantienen los documentos solicitados por la plantilla sin asignar versiones ficticias. La denominación VFINAL identifica el software integrado recuperado, no una certificación del montaje definitivo.

## Arquitectura

```mermaid
flowchart TD
    A[ESP32-CAM] -->|WiFi / MJPEG| B[Python + YOLO + Tkinter]
    B -->|WiFi / TCP 3333| C[ESP32 principal]
    D[IR, inductivo y capacitivos] --> C
    C -->|PWM| E[Servomotores]
    C -->|I2C| F[Pantalla LCD]
    C -->|Mensajes de decisión| B
    B --> G[Puente HTTP local]
    G -->|Proxy Vite| H[Aplicación web React]
```

El reconocimiento se ejecuta en la computadora y no en la ESP32-CAM. El firmware contempla el uso de sensores como respaldo de la clasificación visual. La aplicación web es de solo lectura y no controla actuadores. El modo demostración utiliza datos simulados separados de los eventos reales.

## Estado y limitaciones

| Función | Estado según el código recuperado |
|---|---|
| Reconocimiento de papel, plástico y metal | Dos modelos YOLO incluidos; selección desde la interfaz. |
| Clasificación y categoría no reconocida | Lógica de decisiones y control de tres servomotores. |
| Registro de eventos | El puente registra mensajes PASO; no confirma el depósito físico. |
| Nivel de llenado | Sin telemetría real de los cuatro ultrasónicos en este paquete. |
| Humo/gas | Sin telemetría real en este paquete. |
| Pesaje | Sin datos operativos en este paquete. |
| App web | Monitoreo local y demostración; no se dispone de URL pública confirmada. |

La presencia de código no certifica las conexiones físicas ni el funcionamiento de los componentes. No se han cambiado los pines ni la lógica de control. Antes de reprogramar, comprobar el cableado real y la configuración de WiFi. Las credenciales locales no se publican.

## Código y ejecución

- [Código integrado y guía rápida](./Source%20code/LEEME_PRIMERO.txt)
- [Reconocimiento de materiales](./Source%20code/deteccionMateriales/README.md)
- [Instalación de Python](./Source%20code/deteccionMateriales/INSTALACION.md)
- [Aplicación web](./Source%20code/web/README.md)

Los archivos de Firebase incluidos en el código son referencias de una alternativa de integración; el modo hardware actual utiliza el puente HTTP local. El archivo `Source code/main.ino` de la plantilla, si todavía existe, corresponde a un ejemplo ajeno a SELECTA y no debe cargarse en el prototipo.
