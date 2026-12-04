# Detección y clasificación de materiales

Interfaz de escritorio (Tkinter) que detecta **metal, papel y plástico** con el modelo YOLO11n-seg `best_materiales.pt` y envía el resultado por **WiFi** a un **ESP32**. El ESP32 mueve **3 compuertas (servos de 180°)**, muestra el estado en una **LCD I2C** y, si la cámara no reconoció el objeto, decide con **1 sensor inductivo y 2 capacitivos**.

## Ejecutar

```bash
cd "D:/Proyectos Python/deteccionMateriales"
python interfazMateriales.py
```

Requiere los paquetes de `requirements.txt`. Tkinter viene con Python. Para instalar todo en otro equipo, paso a paso, sigue [INSTALACION.md](INSTALACION.md).

## Archivos

| Archivo | Para qué sirve |
|---|---|
| `interfazMateriales.py` | La interfaz |
| `controlESP32.py` | Conexión con el ESP32 por WiFi (TCP, puerto 3333) y lógica de cuándo enviar un objeto |
| `fuenteVideo.py` | Lector del stream MJPEG de la ESP32-CAM, con reconexión automática |
| `best_materiales.pt` | Modelo YOLO11n-seg (100 épocas, 512 px, clases `metal`, `paper`, `plastic`) |
| `best_v2.pt` | Modelo más reciente (clases `Metal`, `Papel`, `Plastico`); se elige con **Cambiar modelo** |
| `esp32/clasificadorESP32/clasificadorESP32.ino` | Sketch del ESP32 |
| `esp32cam_envioIP/esp32cam_envioIP.ino` | Sketch de la ESP32-CAM (stream de video) |
| `requirements.txt` | Versiones probadas de los paquetes de Python |
| `INSTALACION.md` | Guía para replicar el sistema en otro equipo |
| `configuracion.json` | Se crea solo: confianza, IP del ESP32, tiempos y compuertas |
| `clasificados.csv` | Se crea solo: cada objeto que reconoció la cámara (fecha, material, confianza) |
| `capturas/` | Imágenes guardadas con **Captura** |

## Cómo se decide cada objeto

```
banda:  [cámara] ──► [IR] ──► [inductivo / capacitivos] ──► compuerta 1 ──► compuerta 2 ──► compuerta 3 ──► fin (no identificados)
```

1. **Cámara (manda siempre):** Python confirma el material en varios cuadros seguidos y lo envía al ESP32. En ese mismo momento, el ESP32 programa la compuerta del material: espera su **retardo desde cámara**, gira al **ángulo activo**, se queda así el tiempo **abierta** y vuelve al **ángulo de reposo**. No espera al IR. La LCD muestra `Analizando...` y luego, por ejemplo, `Cam PAPEL 92%`.
2. **IR de salida de la cámara:** cuando pasa un objeto:
   - si la cámara lo había reconocido (dentro de la **validez**), solo se registra que ya pasó y no se hace nada más;
   - si no lo había reconocido, el ESP32 **espera a que llegue a cualquiera de los sensores**, como máximo la **espera máxima hasta los sensores**.
3. **Sensores:** en cuanto se activa el primer sensor, el ESP32 espera la **confirmación** (150 ms por defecto) y decide:
   - **inductivo activo → metal**. Tiene prioridad porque los capacitivos también detectan el metal;
   - si no, los dos capacitivos son **independientes**: **gana el que se active primero** (capacitivo 1 → plástico, capacitivo 2 → papel). Si se activan en el mismo instante, es un empate.

   La compuerta del material espera su **retardo desde sensor**, contado desde que se activó el primer sensor.
4. **No identificado:** si el objeto no llega a ningún sensor dentro de la espera máxima, o los capacitivos empatan, ninguna compuerta se mueve.

El ESP32 sigue en orden los objetos que pasan el IR. Si el primero de la fila ya lo clasificó la cámara, su paso por los sensores se ignora y no se confunde con el siguiente.

La LCD muestra en la línea 1 el estado (`Esperando objeto`, `Analizando...`, `Cam PAPEL 92%`, `Esperando sensor`) y en la línea 2 el último resultado con su origen (`PAPEL-camara`, `METAL-sensor`, `NO IDENTIFICADO`). En una LCD de 20x4 también muestra los contadores por material y la IP.

### Cómo ajustar los tiempos

- **Retardo desde cámara:** lo que tarda el objeto desde que la cámara lo reconoce hasta llegar a su compuerta.
- **Retardo desde sensor:** lo que tarda desde que activa el primer sensor hasta llegar a su compuerta.
- **Validez del resultado de cámara:** mayor que lo que tarda el objeto desde la cámara hasta el IR (por defecto 15 s). Si es menor, un objeto reconocido que pasa el IR después se trata como desconocido y también pasa por los sensores.
- **Espera máxima hasta los sensores:** mayor que lo que tarda el objeto desde el IR hasta el último sensor.

## Uso

1. **Cámara:** escribe el número de la cámara USB (`0`, `1`…) o la IP de la ESP32-CAM y pulsa **Conectar**. También puedes abrir una imagen o un video.
2. **ESP32:** escribe la IP que muestra su LCD al encender y pulsa **Conectar**. La interfaz le envía la configuración de las compuertas.
3. **Compuertas…:** asigna el material de cada compuerta y ajusta ángulos y tiempos. Botones de prueba:
   - **Probar** mueve la compuerta;
   - **Simular cámara** envía un resultado como si la cámara lo hubiera reconocido;
   - **Simular paso por IR** hace como si un objeto pasara el IR. Sin un resultado de cámara pendiente, el ESP32 queda esperando a que pongas algo delante de un sensor real.
4. Activa **Envío automático al ESP32**.

### Panel

- **Materiales:** por material muestra cuántos hay **en vista** y cuántos se clasificaron por **cámara** o por **sensores**, además del total de **no identificados**. Desmarca un material para ignorarlo: no se dibuja ni se envía.
- **Confianza mínima:** se recomienda **0,50–0,60**; con valores bajos aparecen detecciones sobrantes.
- **Tiempo mínimo entre objetos:** tras enviar un objeto, no se envía otro hasta que pase este tiempo.
- **Cuadros seguidos para confirmar:** el mismo material debe verse en esa cantidad de cuadros seguidos antes de enviarse.
- **Esperar a que la zona quede vacía:** tras enviar un objeto, no se envía otro hasta que la cámara deje de ver objetos durante 3 cuadros. Evita enviar dos veces el mismo objeto si se queda quieto bajo la cámara.
- **Reiniciar ESP32:** pone las compuertas en reposo y borra los resultados pendientes.
- **Registro:** cada reconocimiento, paso por el IR, lectura de sensores y movimiento de compuerta. Arriba a la derecha, cuántos resultados de cámara esperan al IR.

## ESP32

### Conexiones (ESP32 DevKit)

| Elemento | GPIO |
|---|---|
| Servo compuerta 1 / 2 / 3 (señal) | 25 / 26 / 27 |
| IR de salida de la cámara | 32 |
| Sensor inductivo (metal) | 33 |
| Sensor capacitivo 1 (plástico) | 14 |
| Sensor capacitivo 2 (papel) | 13 |
| LCD I2C: SDA / SCL | 21 / 22 |

- **Sensores inductivos y capacitivos:** casi siempre trabajan a 12–24 V. **No los conectes directo al ESP32**, que trabaja a 3,3 V: usa un optoacoplador (PC817) o un divisor de tensión en cada salida.
- **Nivel al detectar:** se configura por tipo de sensor al inicio del sketch. Con `true` el sensor cuenta como activo en `LOW` y la entrada usa pull-up interna; con `false` cuenta como activo en `HIGH` y usa pull-down interna.

  | Constante | Valor | Sensor |
  |---|---|---|
  | `IR_ACTIVO_EN_BAJO` | `true` | IR: da `LOW` al detectar |
  | `CAPACITIVOS_ACTIVO_EN_BAJO` | `true` | Capacitivos: dan `LOW` al detectar |
  | `INDUCTIVO_ACTIVO_EN_BAJO` | `false` | Inductivo: da `HIGH` al detectar |

- **Comprobar el cableado:** en el Monitor Serie escribe `S` con un objeto delante de cada sensor y sin él. Responde `IR,<ir>,<inductivo>,<cap_plastico>,<cap_papel>`, con `1` = detectando. Si un sensor marca `1` sin objeto, invierte su constante.
- **Servos:** aliméntalos con una **fuente externa de 5–6 V y al menos 2 A**, con **GND común** con el ESP32. La señal de 3,3 V del ESP32 la aceptan casi todos los servos.
- **LCD:** el módulo PCF8574 suele estar en la dirección `0x27`; algunos vienen en `0x3F`. Si la pantalla no muestra nada, cambia `LCD_DIRECCION` y ajusta el contraste con el potenciómetro de la placa I2C. Para una 20x4, pon `LCD_COLUMNAS = 20` y `LCD_FILAS = 4`.

### Cargar el sketch

1. Abre `esp32/clasificadorESP32/clasificadorESP32.ino` en el Arduino IDE.
2. Pon tu red en `WIFI_SSID` y `WIFI_CLAVE`. Tiene que ser WiFi de 2,4 GHz.
3. Elige la placa **ESP32 Dev Module** y súbelo.

No necesita librerías extra: los servos se manejan con el PWM del ESP32 (LEDC) y la LCD con `Wire`. Compila con el núcleo `esp32` 3.x.

Al encender, la LCD muestra la IP. También puedes verla en el Monitor Serie (`WIFI,<ip>`), donde además puedes escribir las mismas órdenes que envía la interfaz para probar sin la PC.

### Protocolo (una orden por línea, por TCP puerto 3333 o por USB a 115200)

| PC → ESP32 | Qué hace |
|---|---|
| `E,ANALIZANDO` / `E,VACIO` | Estado de la cámara para la LCD |
| `O,<M\|P\|L>,<confianza>` | La cámara reconoció un objeto (M metal, P papel, L plástico) |
| `C,<n>,<M\|P\|L>,<reposo>,<activo>,<retardo_camara>,<retardo_sensor>,<abierta>` | Configura la compuerta `n` (ángulos en grados, tiempos en ms) |
| `P,<validez>,<espera>,<confirmacion>` | Validez del resultado de cámara, espera máxima hasta los sensores y confirmación entre sensores (ms) |
| `T,<n>` | Prueba la compuerta `n` |
| `I` | Simula el paso de un objeto por el IR |
| `R` | Reinicia: compuertas en reposo y sin pendientes |
| `S` | Pide el estado de IR y sensores |

| ESP32 → PC | Significado |
|---|---|
| `LISTO,<ip>` | Conexión aceptada |
| `CAMARA,<mat>,<conf>,<pendientes>` | Resultado de cámara recibido; su compuerta queda programada |
| `IR_CAMARA,<mat>,<pendientes>` | Pasó el IR un objeto ya clasificado por cámara |
| `ESPERA_SENSORES` | Pasó el IR un objeto sin reconocer; se espera a que llegue a un sensor |
| `SENSOR_IGNORADO` | Un sensor se activó con un objeto ya clasificado por cámara |
| `SENSORES,<ind>,<cap_plastico>,<cap_papel>,<primero>,<ms_plastico>,<ms_papel>` | Lo que leyeron los sensores; `primero` es `L` (plástico), `P` (papel), `=` (empate) o `-` (ninguno); los ms indican cuándo se activó cada capacitivo desde el primer sensor |
| `PASO,<CAMARA\|SENSORES\|NINGUNO>,<mat\|X>,<compuerta>` | Decisión tomada y compuerta programada |
| `DESCARTA,<mat>` | Un objeto reconocido por cámara no pasó por el IR dentro de la validez (su compuerta ya se había activado) |
| `ABRE,<n>` / `CIERRA,<n>` | Movimiento de compuerta |
| `IR,...` / `PENDIENTES,<n>` | Respuesta a `S` |
| `OK,...` / `ERROR,...` | Confirmación o error |

## Rendimiento

En la CPU de este equipo el modelo tarda unos 40–65 ms por cuadro a 480–640 px, unos 15–20 FPS.

## Limitaciones conocidas

- El dataset de entrenamiento es pequeño (930 imágenes). Con tus objetos, tu fondo y tu luz puede equivocarse más de lo que dicen las métricas de Colab. Si pasa, añade fotos propias en Roboflow y reentrena.
- Los resultados de cámara se asignan en orden a los objetos que pasan el IR. Si un objeto se reconoce pero no pasa por el IR (lo retiran a mano), el siguiente objeto tomaría su resultado; la **validez** limita ese riesgo y lo descarta pasado ese tiempo.
- Distinguir papel de plástico con sensores capacitivos depende de cómo calibres la sensibilidad de cada uno y de su posición: como gana el primero en activarse, si un capacitivo está antes en la banda que el otro, tenderá a ganar siempre. Colócalos a la misma altura del IR, uno frente al otro. La cámara siempre tiene prioridad.
