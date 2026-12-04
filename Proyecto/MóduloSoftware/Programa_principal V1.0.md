# Programa principal – V1.0

## Captura y transmisión de imágenes

> Reconstrucción documental por etapas a partir del código integrado recuperado. No constituye una copia histórica independiente ni acredita que esta etapa se haya probado por separado. Los fragmentos son extractos del código disponible; no son programas autónomos.

**Objetivo:** iniciar la cámara ESP32-CAM y transmitir imágenes por WiFi a la computadora.

**Archivos de referencia:** [esp32cam_envioIP.ino](./Source%20code/deteccionMateriales/esp32cam_envioIP/esp32cam_envioIP.ino) y [fuenteVideo.py](./Source%20code/deteccionMateriales/fuenteVideo.py).

### 1. Servidores de la cámara

El firmware usa HTTP: puerto 80 para la página principal, fotografía y flash; puerto 81 para el flujo MJPEG. Fragmento original:

```cpp
void iniciarServidores() {
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();
  config.server_port = 80;
  httpd_uri_t inicio = { "/", HTTP_GET, manejarInicio, NULL };
  httpd_uri_t foto = { "/foto", HTTP_GET, manejarFoto, NULL };
  httpd_uri_t flash = { "/flash", HTTP_GET, manejarFlash, NULL };
  if (httpd_start(&servidorWeb, &config) == ESP_OK) {
    httpd_register_uri_handler(servidorWeb, &inicio);
    httpd_register_uri_handler(servidorWeb, &foto);
    httpd_register_uri_handler(servidorWeb, &flash);
  }

  config.server_port = 81;
  config.ctrl_port += 1;
  httpd_uri_t stream = { "/stream", HTTP_GET, manejarStream, NULL };
  if (httpd_start(&servidorStream, &config) == ESP_OK) {
    httpd_register_uri_handler(servidorStream, &stream);
  }
}
```
### 2. Recepción del video

Python convierte la IP ingresada en una URL de transmisión. Fragmento original:

```python
def url_stream(valor):
    valor = valor.strip()
    if valor.startswith(("http://", "https://")):
        return valor
    if ":" in valor:
        return f"http://{valor}/stream"
    return f"http://{valor}:81/stream"
```
### 3. Verificación propuesta

Con los dispositivos conectados a la misma red, consultar la IP de la cámara en el monitor serie y abrir `http://IP_CAMARA/` o `http://IP_CAMARA:81/stream`. Usar las credenciales localmente; no publicarlas. En esta etapa documental no se añade todavía la clasificación ni el control de actuadores.
