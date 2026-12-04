# Interfaz y acceso – V2.0

> Etapa documental reconstruida a partir del software integrado recuperado. No corresponde a una versión histórica independiente de una aplicación.

## Interfaz de control local

La etapa de control incorpora una pantalla LCD I2C y comunicación con el segundo ESP32. La página de la cámara de [V1.0](./URL%20APP%20WEB%20V1.0.md) sigue siendo la interfaz HTTP de referencia.

El puerto TCP 3333 sirve para comandos y mensajes del ESP32 principal; no es una página web. No se dispone de una URL de una aplicación independiente de esta etapa.

Código: [clasificadorESP32.ino](./Source%20code/deteccionMateriales/esp32/clasificadorESP32/clasificadorESP32.ino).
