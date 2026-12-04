# Programa principal – V3.0

## Visión artificial e integración de los microcontroladores

> Reconstrucción documental por etapas a partir del código integrado recuperado. No constituye una copia histórica independiente ni acredita que esta etapa se haya probado por separado. Los fragmentos son extractos del código disponible; no son programas autónomos.

**Objetivo:** recibir video de la cámara, reconocer materiales en la computadora con YOLO y comunicar la categoría al ESP32 principal para la clasificación.

Se integran las funciones de [V1.0](./Programa_principal%20V1.0.md) y [V2.0](./Programa_principal%20V2.0.md).

### 1. Código de reconocimiento

- [interfazMateriales.py](./Source%20code/deteccionMateriales/interfazMateriales.py): interfaz Tkinter, inferencia, configuración y coordinación.
- [fuenteVideo.py](./Source%20code/deteccionMateriales/fuenteVideo.py): recepción de imágenes.
- [controlESP32.py](./Source%20code/deteccionMateriales/controlESP32.py): confirmación de detecciones y conexión con el ESP32.
- [best_materiales.pt](./Source%20code/deteccionMateriales/best_materiales.pt) y [best_v2.pt](./Source%20code/deteccionMateriales/best_v2.pt): modelos YOLO disponibles.
- [configuracion.json](./Source%20code/deteccionMateriales/configuracion.json): parámetros recuperados.

Extracto original de la inferencia en `bucle_inferencia`:

```python
resultado = modelo.predict(frame, imgsz=IMGSZ, conf=self.conf, iou=IOU, verbose=False)[0]
detecciones = extraer_detecciones(resultado, modelo.names)
```
### 2. Envío de la decisión

El programa confirma detecciones consecutivas según su configuración y envía una orden `O,código,confianza` al ESP32. Extracto original de `enviar_objeto`:

```python
    def enviar_objeto(self, clase, confianza, simulado=False):
        codigo = CODIGOS.get(clase)
        if codigo is None:
            self.registrar(f"{nombre_clase(clase)} no se puede enviar al ESP32")
            return
        if not self.esp32.enviar(f"O,{codigo},{round(confianza * 100)}"):
            self.registrar(f"No se pudo enviar {nombre_clase(clase)}: ESP32 desconectado")
            return
```
Los códigos del firmware son `M` para metal, `P` para papel, `L` para plástico y `X` para no identificado (este último como resultado del firmware). El ESP32 conserva la lógica de respaldo mediante sensores.

### 3. Ejecución de referencia

Desde la carpeta `Source code/deteccionMateriales`, con la cámara y el ESP32 configurados en la misma red:

```bash
python -m pip install -r requirements.txt
python interfazMateriales.py
```

La interfaz permite seleccionar el modelo y conectar las direcciones de ambos dispositivos. Esta ejecución utiliza el código integrado existente, no un archivo histórico independiente de V3.0. La aplicación web se documenta en VFINAL.
