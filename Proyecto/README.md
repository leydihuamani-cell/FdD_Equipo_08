# Módulo de Software – SELECTA

**Equipo 08 | Fundamentos de Diseño**

El módulo de software de SELECTA integra inteligencia artificial, visión artificial, programación de microcontroladores y desarrollo web para el reconocimiento y clasificación automática de residuos sólidos.

## Tecnologías utilizadas

- Python.
- YOLO.
- OpenCV.
- ESP32.
- ESP32-CAM.
- Arduino IDE.
- React.
- TypeScript.
- Vite.

## Funcionamiento

1. Captura de imágenes mediante la ESP32-CAM.
2. Transmisión de imágenes mediante WiFi.
3. Procesamiento de imágenes mediante OpenCV.
4. Reconocimiento de materiales utilizando YOLO.
5. Comunicación de los resultados al ESP32 principal.
6. Accionamiento de los mecanismos de clasificación.
7. Registro y visualización de la información.

## Inteligencia artificial

El sistema utiliza modelos de reconocimiento de materiales mediante YOLO, orientados a la identificación de papel, plástico y metal.

## Aplicación web

SELECTA – Smart Waste Management es una interfaz de monitoreo que permite visualizar los registros y la información del proceso de clasificación de residuos.

## Código fuente

- [Sistema de reconocimiento de materiales](./Source%20code/deteccionMateriales/)
- [Programa principal](./Source%20code/deteccionMateriales/interfazMateriales.py)
- [Modelos de inteligencia artificial](./Source%20code/deteccionMateriales/)
- [Programación del ESP32](./Source%20code/deteccionMateriales/esp32/)
- [Programación de la ESP32-CAM](./Source%20code/deteccionMateriales/esp32cam_envioIP/)
- [Aplicación web SELECTA](./Source%20code/web/)

---
