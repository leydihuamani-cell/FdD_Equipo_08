# Interfaz de monitoreo – Versión 1.0 (Base inicial)

## Descripción

La primera etapa establece la visualización de imágenes mediante el servidor HTTP de la ESP32-CAM, conectado a la red WiFi local.

## Acceso local

- Página de la cámara: `http://IP_CAMARA/`
- Transmisión de video: `http://IP_CAMARA:81/stream`

La dirección IP se obtiene desde el monitor serie y depende de la red utilizada.

## Estado

Base de comunicación visual para el desarrollo de la interfaz de reconocimiento.

[Código de la cámara](./Source%20code/deteccionMateriales/esp32cam_envioIP/esp32cam_envioIP.ino).
