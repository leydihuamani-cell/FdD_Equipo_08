# Interfaz y acceso – V1.0

> Etapa documental reconstruida a partir del software integrado recuperado. No corresponde a una versión histórica independiente de una aplicación.

## Visualización de la cámara por WiFi

La cámara dispone de una página HTTP propia, no de una aplicación de monitoreo independiente.

- Página local: `http://IP_CAMARA/`
- Video: `http://IP_CAMARA:81/stream`
- Fotografía: `http://IP_CAMARA/foto`

Sustituir `IP_CAMARA` por la dirección que indique el monitor serie. Solo funciona en la red accesible a la cámara.

Código: [esp32cam_envioIP.ino](./Source%20code/deteccionMateriales/esp32cam_envioIP/esp32cam_envioIP.ino).
