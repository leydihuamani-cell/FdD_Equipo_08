# SELECTA · Módulo Software

**Equipo 08 | Fundamentos de Diseño | Universidad Peruana Cayetano Heredia**

Sistema de reconocimiento y clasificación de residuos con visión artificial, ESP32 y una aplicación web de monitoreo. *Separa hoy, transforma el mañana.*

## Estructura del proyecto

```text
MóduloSoftware/
├── Source code/
│   ├── deteccionMateriales/
│   │   ├── interfazMateriales.py        # Interfaz principal y reconocimiento YOLO
│   │   ├── controlESP32.py             # Comunicación y control por WiFi
│   │   ├── fuenteVideo.py              # Recepción de video
│   │   ├── selecta_web.py              # Puente HTTP local
│   │   ├── best_materiales.pt          # Modelo de reconocimiento
│   │   ├── best_v2.pt                  # Modelo alternativo
│   │   ├── configuracion.json          # Parámetros de funcionamiento
│   │   ├── requirements.txt            # Dependencias
│   │   ├── esp32/                      # Firmware de clasificación
│   │   └── esp32cam_envioIP/            # Firmware de cámara
│   └── web/                            # Aplicación web React + TypeScript
├── Evidencias de pruebas/
│   └── clasificados.csv                # Registros de reconocimiento
└── README.md                           # Guía de integración
```

## 1. Instalación de dependencias

En una computadora con Python y Node.js, desde la raíz del repositorio:

```bash
cd "Proyecto/MóduloSoftware/Source code/deteccionMateriales"
python -m pip install -r requirements.txt
```

Consulta la [guía de instalación](./Source%20code/deteccionMateriales/INSTALACION.md) para los requisitos específicos.

## 2. Modelos de inteligencia artificial

El reconocimiento se ejecuta en la computadora mediante YOLO y OpenCV. Los modelos `best_materiales.pt` y `best_v2.pt` se conservan en la carpeta de detección y se seleccionan desde la interfaz. Se reconocen papel, plástico y metal. No se dispone de las métricas originales de entrenamiento en el paquete recuperado.

## 3. Ejecutar el reconocimiento

Desde la carpeta `deteccionMateriales`:

```bash
python interfazMateriales.py
```

Seleccionar el modelo, conectar la cámara y el ESP32 principal desde la interfaz. La cámara también admite pruebas mediante cámara USB, imagen o video según el programa.

## 4. Configuración de los ESP32

- [ESP32-CAM](./Source%20code/deteccionMateriales/esp32cam_envioIP/esp32cam_envioIP.ino): captura y transmisión de imágenes por WiFi.
- [ESP32 principal](./Source%20code/deteccionMateriales/esp32/clasificadorESP32/clasificadorESP32.ino): recepción de resultados, lógica de sensores, accionamiento de tres servomotores y pantalla LCD.

La computadora y ambos dispositivos deben estar en la misma red local. Si se requiere reprogramar, configurar las credenciales WiFi localmente y comprobar los pines y conexiones antes de cargar el firmware. No publicar contraseñas.

## 5. Ejecutar la aplicación web

En una segunda terminal, desde la raíz del repositorio:

```bash
cd "Proyecto/MóduloSoftware/Source code/web"
npm install
npm run build
npm run dev
```

Abrir la dirección que indique Vite en el navegador. En Ajustes se puede seleccionar el modo demostración o hardware real. El modo demostración usa datos simulados; el modo hardware requiere el programa Python activo. La aplicación es de solo lectura y no controla los actuadores.

No se incluye un enlace público permanente: el acceso local depende de que los servicios estén encendidos y conectados. Consulta el [código de la aplicación](./Source%20code/web/).

## 6. Flujo de datos

```mermaid
flowchart TD
    A[ESP32-CAM] -->|WiFi / MJPEG| B[Python + OpenCV + YOLO]
    B -->|TCP 3333| C[ESP32 principal]
    D[IR, inductivo y capacitivos] --> C
    C -->|PWM| E[Servomotores]
    C -->|I2C| F[LCD]
    C -->|Decisiones de clasificación| B
    B --> G[Puente HTTP local]
    G --> H[Aplicación web SELECTA]
```

## 7. Comunicación y servicios

| Sistema | Comunicación | Función |
|---|---|---|
| Cámara | HTTP / MJPEG, puerto 81 para stream | Video del residuo |
| ESP32 principal | TCP, puerto 3333 | Resultados y control |
| Puente Python | HTTP local, puerto 8765 | Eventos de clasificación |
| Aplicación web | React + Vite | Monitoreo de solo lectura |

## 8. Evidencias y alcance

- [Registro de clasificación (CSV)](./Evidencias%20de%20pruebas/clasificados.csv): fecha, material, confianza y fuente de reconocimiento. No equivale a una medición de precisión global ni confirma el depósito físico del residuo.
- El código disponible no transmite lecturas reales de llenado, humo ni pesaje a la aplicación. El pesaje queda como mejora pendiente.
- La validación del hardware y la compilación en el equipo del usuario deben realizarse por separado.

---
**SELECTA — Equipo 08**
