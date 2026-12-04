# Módulo Software – SELECTA

Equipo 08 | Fundamentos de Diseño | Universidad Peruana Cayetano Heredia

El software integra la recepción de video, el reconocimiento de materiales, la comunicación con el microcontrolador y una interfaz web de monitoreo. Esta documentación corresponde al paquete de software integrado recuperado por el equipo; no acredita por sí sola la validación física de todas las funciones.

## Versiones

| Versión | Programa principal | Interfaz de usuario |
|---|---|---|
| V1.0 | [Captura y transmisión](./Programa_principal%20V1.0.md) | [Página de la cámara](./URL%20APP%20WEB%20V1.0.md) |
| V2.0 | [Control electrónico](./Programa_principal%20V2.0.md) | [Control local y LCD](./URL%20APP%20WEB%20V2.0.md) |
| V3.0 | [Reconocimiento e integración](./Programa_principal%20V3.0.md) | [Interfaz de escritorio](./URL%20APP%20WEB%20V3.0.md) |
| VFINAL | [Software integrado](./Programa_principal%20VFINAL.md) | [Aplicación web](./URL%20APP%20WEB%20VFINAL.md) |

V1.0, V2.0 y V3.0 son reconstrucciones documentales por etapas basadas en el código integrado recuperado; no se conservan copias históricas independientes. VFINAL identifica el software integrado disponible, no una certificación del montaje definitivo. Los fragmentos no sustituyen los programas completos conservados en Source code.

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

- [Guía rápida](#puesta-en-marcha)
- [Reconocimiento de materiales](./Source%20code/deteccionMateriales/README.md)
- [Instalación de Python](./Source%20code/deteccionMateriales/INSTALACION.md)
- [Aplicación web](./Source%20code/web/README.md)

Los archivos de Firebase incluidos en el código son referencias de una alternativa de integración; el modo hardware actual utiliza el puente HTTP local. El archivo `Source code/main.ino` de la plantilla, si todavía existe, corresponde a un ejemplo ajeno a SELECTA y no debe cargarse en el prototipo.


## Puesta en marcha

SELECTA — integración local

1. Conserva los ESP32 ya programados con el hotspot actual. No vuelvas a cargar los .ino por ahora. Los .ino incluidos tienen marcadores TU_WIFI_ACTUAL y TU_CONTRASENA_ACTUAL, porque no se pudo recuperar la contraseña nueva. Si necesitas reprogramarlos, completa ambos campos localmente antes de subirlos.
2. Conecta la laptop y los dos ESP32 al mismo hotspot de 2,4 GHz. IP recuperadas: cámara 172.23.186.56 (http://172.23.186.56:81/stream), ESP32 principal 172.23.186.166 (TCP 3333). Si DHCP cambia las IP, actualiza las direcciones en la ventana Python.
3. En la carpeta deteccionMateriales, con tu entorno Python habitual, ejecuta python interfazMateriales.py. Si faltan dependencias usa el entorno que ya funcionaba o python -m pip install -r requirements.txt. Selecciona el modelo que ya utilizabas y conecta cámara y ESP32 como antes. Cierra la versión anterior para evitar dos conexiones al hardware.
4. En otra terminal de VS Code, en la carpeta web, ejecuta npm.cmd install, después npm.cmd run build y npm.cmd run dev. Abre la dirección Local que muestre Vite. En Ajustes selecciona Hardware real.
5. En Ajustes > Conecta con SELECTA se genera el QR local automáticamente cuando la IP de red se identifica. Si no aparece, copia la dirección Network de Vite a web/.env en VITE_PUBLIC_URL y reinicia Vite. El celular debe estar en la misma red y el firewall debe permitir la conexión de Vite solo en esa red de confianza. Este QR no es público.
6. El puente HTTP local escucha únicamente en 127.0.0.1:8765 y Vite lo consulta sin abrir una segunda conexión al ESP32. Se registran mensajes PASO reales (decisión de clasificación, no prueba de almacenamiento). Los registros del puente duran la sesión Python. No usa Firebase para el modo hardware actual.
7. El firmware recibido no tiene cuatro lecturas ultrasónicas: en hardware real aparecen sin datos. El humo y pesaje están en próximas actualizaciones. No se modificaron pines ni rutinas de actuadores. No se da por confirmado el depósito físico del residuo.
8. Verificación realizada: sintaxis Python, transpilación sintáctica TypeScript y prueba del endpoint con eventos de prueba. No se pudo instalar dependencias npm en el entorno de revisión, por lo que falta verificar npm run build en tu PC; tampoco se probó el hardware físicamente.
