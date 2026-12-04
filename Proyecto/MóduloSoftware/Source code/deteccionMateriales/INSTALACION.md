# Guía de instalación y puesta en marcha

Esta guía explica cómo replicar en otro equipo el sistema de **detección y clasificación de materiales** (metal, papel y plástico): qué se necesita, en qué orden se instala cada parte, para qué sirve cada archivo y cómo se configura. El funcionamiento interno y el protocolo están en el [README.md](README.md).

---

## 1. Qué es el sistema

```
                  WiFi (stream MJPEG, puerto 81)
 [ESP32-CAM] ─────────────────────────────────────► [PC con Python]
                                                    interfazMateriales.py
                                                    detecta con YOLO
                                                            │
                              WiFi (TCP, puerto 3333)       │
 [ESP32 clasificador] ◄─────────────────────────────────────┘
   ├─ 3 servos de 180° (compuertas)
   ├─ 1 sensor IR a la salida de la cámara
   ├─ 1 sensor inductivo (metal)
   ├─ 2 sensores capacitivos (plástico y papel)
   └─ LCD I2C 16x2 o 20x4

 banda:  [cámara] ──► [IR] ──► [sensores] ──► compuerta 1 ──► compuerta 2 ──► compuerta 3 ──► fin
```

1. La **ESP32-CAM** transmite video por WiFi.
2. La **PC** reconoce el material con el modelo YOLO y se lo envía al ESP32 clasificador.
3. El **ESP32 clasificador** abre la compuerta del material después de un tiempo configurable.
4. Si la cámara no reconoció el objeto, cuando este pasa por el IR el ESP32 espera a que llegue a los sensores (inductivo y capacitivos) y decide con ellos.
5. La **LCD** muestra el estado y el resultado.

---

## 2. Qué se necesita

### Hardware

| Elemento | Cantidad | Notas |
|---|---|---|
| PC con Windows 10/11 | 1 | No necesita tarjeta gráfica; el modelo corre en la CPU (40–65 ms por cuadro) |
| ESP32-CAM AI-Thinker (sensor OV2640) | 1 | Con su programador (ESP32-CAM-MB o adaptador FTDI) |
| ESP32 DevKit (ESP32-WROOM-32) | 1 | Controla compuertas, sensores y LCD |
| Servos de 180° | 3 | Uno por compuerta |
| Sensor IR (tipo FC-51) | 1 | A la salida de la cámara |
| Sensor inductivo | 1 | Detecta metal |
| Sensores capacitivos | 2 | Uno calibrado para plástico y otro para papel |
| LCD I2C 16x2 o 20x4 (módulo PCF8574) | 1 | |
| Fuente de 5–6 V y al menos 2 A | 1 | Para los servos |
| Fuente de 12–24 V | 1 | Si los sensores inductivo y capacitivos la requieren |
| Optoacopladores PC817 o divisores de tensión | 3 | Para bajar la salida de los sensores de 12–24 V a 3,3 V |
| Router WiFi de 2,4 GHz | 1 | La PC, la ESP32-CAM y el ESP32 deben estar en la misma red |

### Software

| Programa | Versión probada | Para qué |
|---|---|---|
| Python | 3.15.2 | Ejecutar la interfaz |
| Paquetes de Python | ver `requirements.txt` | YOLO, OpenCV, conexión con el ESP32 |
| Arduino IDE | 2.x | Cargar los sketches en la ESP32-CAM y el ESP32 |
| Núcleo `esp32` de Espressif (en el Arduino IDE) | 3.3.12 | Compilar para ESP32 y ESP32-CAM |

---

## 3. Archivos del proyecto

Copia la carpeta `deteccionMateriales` completa al otro equipo.

| Archivo | Para qué sirve | ¿Se edita? |
|---|---|---|
| `interfazMateriales.py` | Programa principal: video, detección, panel de control y comunicación con el ESP32 | No |
| `controlESP32.py` | Conexión TCP con el ESP32, nombres de materiales y lógica de cuándo enviar un objeto | No |
| `fuenteVideo.py` | Lee el stream de la ESP32-CAM y se reconecta solo si se corta | No |
| `best_materiales.pt` | Modelo YOLO11n-seg (clases `metal`, `paper`, `plastic`). Es el que se carga al abrir | No |
| `best_v2.pt` | Modelo más reciente (clases `Metal`, `Papel`, `Plastico`). Se elige con **Cambiar modelo** | No |
| `requirements.txt` | Versiones exactas de los paquetes de Python probados | No |
| `esp32cam_envioIP/esp32cam_envioIP.ino` | Sketch de la ESP32-CAM: página, foto, flash y stream de video | **Sí**: red WiFi |
| `esp32/clasificadorESP32/clasificadorESP32.ino` | Sketch del ESP32 clasificador: compuertas, sensores, LCD y servidor TCP | **Sí**: red WiFi y, si hace falta, pines, LCD y niveles de sensores |
| `configuracion.json` | Configuración guardada de la interfaz (anexo A). Se crea solo | Desde la interfaz |
| `clasificados.csv` | Historial de objetos reconocidos por la cámara. Se crea solo | No |
| `capturas/` | Imágenes guardadas con el botón **Captura**. Se crea sola | No |
| `README.md` | Funcionamiento detallado y protocolo de comunicación | No |
| `INSTALACION.md` | Esta guía | No |

**Al copiar a otro equipo:**
- **Puedes no copiar `configuracion.json` y `clasificados.csv`** para empezar desde cero. La interfaz los vuelve a crear con valores por defecto.
- **Si copias `configuracion.json`**, revisa la IP del ESP32 y los tiempos (anexo A), porque son propios de cada instalación.
- **Los dos sketches tienen escrita la red WiFi y la clave del lugar donde se configuraron.** Cámbialas por las del nuevo lugar (etapas 2 y 3) y no compartas los archivos con esa clave fuera del equipo.

---

## Etapa 1. Preparar la PC

1. **Instala Python** desde python.org. Durante la instalación marca **Add python.exe to PATH**.
2. **Copia la carpeta** del proyecto, por ejemplo en `D:\Proyectos Python\deteccionMateriales`.
3. **Instala los paquetes.** Abre una terminal en esa carpeta:
   ```bash
   cd "D:/Proyectos Python/deteccionMateriales"
   ```
   ```bash
   python -m pip install -r requirements.txt
   ```
   Si alguna versión exacta no existe para tu versión de Python, instala sin fijar versiones:
   ```bash
   python -m pip install ultralytics opencv-python pillow pyserial
   ```
4. **Comprueba la instalación:**
   ```bash
   python -c "import ultralytics, cv2, serial, tkinter; print('OK')"
   ```
   Debe mostrar `OK`. La primera vez Ultralytics puede mostrar un aviso sobre su configuración; es normal.

---

## Etapa 2. Programar la ESP32-CAM

1. **Prepara el Arduino IDE.** En **Archivo → Preferencias → URLs adicionales de gestor de placas**, agrega:
   ```
   https://espressif.github.io/arduino-esp32/package_esp32_index.json
   ```
   Luego, en **Herramientas → Placa → Gestor de placas**, instala **esp32 by Espressif Systems** (versión 3.x).
2. **Abre** `esp32cam_envioIP/esp32cam_envioIP.ino`.
3. **Pon tu red WiFi** en `ssid` y `password`. Debe ser de **2,4 GHz**.
4. **Configura la placa** en el menú **Herramientas**:
   - **Placa:** `AI Thinker ESP32-CAM`
   - **Partition Scheme:** `Huge APP (3MB No OTA)`
   - **PSRAM:** `Enabled` (si aparece)
5. **Sube el sketch:**
   - Con la placa **ESP32-CAM-MB**: conéctala por USB y pulsa **Subir**. Si no entra en modo de carga, mantén pulsado **IO0**, pulsa **RST** y suelta **IO0**.
   - Con un **adaptador FTDI**:
     1. Une **IO0 con GND**.
     2. Pulsa **RST** y sube el sketch.
     3. Quita el puente y vuelve a pulsar **RST**.
6. **Anota la IP.** Abre el **Monitor Serie** a **115200**; aparece:
   ```
   Stream:  http://<IP>:81/stream
   ```
7. **Comprueba la cámara** abriendo `http://<IP>/foto` en el navegador. Debe mostrar una foto. Si abres `http://<IP>/` o el stream en el navegador, **ciérralo después**: la ESP32-CAM solo envía video a un cliente a la vez.

Conviene que el router le dé siempre la misma IP a la cámara (reserva DHCP), para no tener que cambiarla en la interfaz.

---

## Etapa 3. Montar y programar el ESP32 clasificador

### 3.1 Conexiones

| Elemento | GPIO del ESP32 |
|---|---|
| Servo compuerta 1 (señal) | 25 |
| Servo compuerta 2 (señal) | 26 |
| Servo compuerta 3 (señal) | 27 |
| IR de salida de la cámara | 32 |
| Sensor inductivo (metal) | 33 |
| Sensor capacitivo 1 (plástico) | 14 |
| Sensor capacitivo 2 (papel) | 13 |
| LCD I2C: SDA | 21 |
| LCD I2C: SCL | 22 |

**Alimentación y niveles:**
- **Servos:** alimentados con la **fuente externa de 5–6 V**, nunca desde el pin 5V del ESP32, que se reiniciaría al moverlos. Une el **GND de la fuente con el GND del ESP32**.
- **Sensores inductivo y capacitivos:** si trabajan a 12–24 V, **su salida no puede ir directo al ESP32** (3,3 V). Usa un optoacoplador PC817 o un divisor de tensión en cada salida.
- **IR y LCD:** se alimentan con 3,3 V o 5 V según el módulo, siempre con GND común.

### 3.2 Ajustes del sketch

Abre `esp32/clasificadorESP32/clasificadorESP32.ino` y revisa las constantes del principio:

| Constante | Valor actual | Cuándo cambiarla |
|---|---|---|
| `WIFI_SSID`, `WIFI_CLAVE` | Red del lugar original | **Siempre**: pon la red del nuevo lugar (2,4 GHz) |
| `LCD_DIRECCION` | `0x27` | Si la LCD no muestra nada, prueba `0x3F` |
| `LCD_COLUMNAS`, `LCD_FILAS` | `16`, `2` | Para una LCD 20x4, pon `20` y `4` |
| `PIN_SERVO`, `PIN_IR_CAMARA`, `PIN_INDUCTIVO`, `PIN_CAPACITIVO_*` | Tabla de 3.1 | Solo si cableas en otros pines |
| `IR_ACTIVO_EN_BAJO` | `true` | El IR da `LOW` al detectar |
| `INDUCTIVO_ACTIVO_EN_BAJO` | `false` | El inductivo da `HIGH` al detectar |
| `CAPACITIVOS_ACTIVO_EN_BAJO` | `true` | Los capacitivos dan `LOW` al detectar |
| `SERVO_MIN_US`, `SERVO_MAX_US` | `500`, `2500` | Si el servo no llega a 0° o 180°, o fuerza en los extremos |

### 3.3 Cargar y comprobar

1. En **Herramientas → Placa**, elige **ESP32 Dev Module** y el puerto COM del ESP32.
2. Pulsa **Subir**. No necesita librerías extra.
3. Al arrancar, la **LCD muestra la IP** del ESP32. También aparece en el Monitor Serie como `WIFI,<ip>`. Anótala.
4. **Comprueba los sensores** desde el Monitor Serie (115200, con fin de línea **Nueva línea**). Escribe `S`:
   - sin ningún objeto debe responder `IR,0,0,0,0`;
   - con un objeto delante de un solo sensor, solo ese debe pasar a `1`. El orden es IR, inductivo, capacitivo plástico, capacitivo papel.

   Si un sensor marca `1` sin objeto, invierte su constante `*_ACTIVO_EN_BAJO` y vuelve a subir el sketch.
5. **Comprueba los servos:** escribe `T,1`, `T,2` y `T,3`. Cada compuerta debe moverse y volver. Hasta que la interfaz envíe la configuración, usan los valores por defecto del sketch.

---

## Etapa 4. Primer arranque de la interfaz

1. **Abre la interfaz:**
   ```bash
   cd "D:/Proyectos Python/deteccionMateriales"
   ```
   ```bash
   python interfazMateriales.py
   ```
   Solo puede haber **una** abierta. Si intentas abrir otra, avisa y se cierra, porque la ESP32-CAM y el ESP32 aceptan una sola conexión.
2. **Cámara:** en el campo **Cámara**, escribe la IP de la ESP32-CAM (por ejemplo `192.168.0.104`) y pulsa **Conectar**. Para una cámara USB escribe su número (`0`, `1`…).
3. **Modelo:** al abrir se carga `best_materiales.pt`. Para usar el más reciente, pulsa **Cambiar modelo** y elige `best_v2.pt`. La interfaz reconoce los nombres de clase en español o en inglés.
4. **ESP32:** en **ESP32 → IP**, escribe la IP que mostró la LCD y pulsa **Conectar**. En el **Registro** deben aparecer tres líneas `ESP32 guardó compuerta…` con los valores enviados.

---

## Etapa 5. Ajustar compuertas y tiempos

Abre **Compuertas…**. Todo se guarda y se envía al ESP32 con **Guardar y enviar**.

### 5.1 Ángulos de cada compuerta

1. Asigna el **Material** de cada compuerta. Cada una debe tener un material distinto.
2. Ajusta **Reposo (°)** (posición que deja pasar el objeto) y **Activo (°)** (posición que lo desvía).
3. Pulsa **Probar**: la compuerta gira al ángulo activo, se queda así el tiempo **Abierta (ms)** y vuelve a reposo. Repite hasta que el movimiento sea correcto.

### 5.2 Tiempos

Mide con un cronómetro, con la banda a su velocidad normal:

| Medición | Se usa para |
|---|---|
| Desde que la cámara reconoce el objeto hasta que llega a cada compuerta | **Retardo desde cámara** de esa compuerta |
| Desde que el objeto activa el primer sensor hasta que llega a cada compuerta | **Retardo desde sensor** de esa compuerta |
| Desde que la cámara lo reconoce hasta que pasa por el IR | **Validez del resultado de cámara**: esa medida más un 50 % |
| Desde que pasa por el IR hasta que llega al último sensor | **Espera máxima hasta los sensores**: esa medida más un margen |
| Lo que tarda el objeto en cruzar la compuerta | **Abierta (ms)** |

La **confirmación entre sensores** (150 ms por defecto) es lo que espera el ESP32, tras activarse el primer sensor, por si también se activa el inductivo. Súbela si alguna lata sale como plástico o papel.

---

## Etapa 6. Verificar el flujo completo

Con la cámara y el ESP32 conectados:

1. **Camino de cámara sin banda:** en **Compuertas…**, pulsa **Simular cámara** en una fila. Su compuerta debe abrirse tras el retardo desde cámara.
2. **Camino de sensores:** pulsa **Simular paso por IR** y pon a mano un objeto frente a un sensor. Debe abrirse la compuerta de ese material tras el retardo desde sensor. Si no lo pones, a los pocos segundos el registro muestra **NO IDENTIFICADO**.
3. **Con objetos reales:** activa **Envío automático al ESP32** y pasa un objeto de cada material.

**Lista de comprobación:**
- [ ] La LCD muestra `Analizando...` mientras la cámara confirma; al reconocer el objeto, la línea 1 muestra `Cam PAPEL 92%` y la línea 2 `PAPEL-camara`.
- [ ] Cada material cae por su compuerta.
- [ ] En el registro, un objeto reconocido por la cámara aparece después como "ya clasificado por cámara" al pasar el IR, **sin** abrir una segunda compuerta.
- [ ] Un objeto tapado o fuera de la vista de la cámara se clasifica por los sensores.
- [ ] No aparecen avisos de "no pasó por el IR dentro de la validez" con objetos que sí pasaron. Si aparecen, sube la validez.

---

## Etapa 7. Uso diario

1. Enciende la ESP32-CAM, el ESP32 y las fuentes.
2. Abre la interfaz, escribe la IP de la ESP32-CAM en **Cámara** y pulsa **Conectar**. Luego pulsa **Conectar** en **ESP32**: su IP se recuerda de la vez anterior.
3. Activa **Envío automático al ESP32**.
4. Al terminar, cierra la ventana. La configuración se guarda sola.

| Control del panel | Recomendado | Efecto |
|---|---|---|
| **Confianza mínima** | 0,50–0,70 | Más alta: menos errores, pero más objetos pasan a los sensores |
| **Tiempo mínimo entre objetos** | 2 s | Tras enviar un objeto, no se envía otro hasta que pase este tiempo |
| **Cuadros seguidos para confirmar** | 3 | El material debe verse en esos cuadros seguidos antes de enviarse |
| **Esperar a que la zona quede vacía** | Activado | Evita enviar dos veces un objeto que se queda quieto bajo la cámara |
| **Reiniciar ESP32** | — | Compuertas a reposo y borra los objetos pendientes (úsalo si algo se desfasa) |

---

## Anexo A. Referencia de `configuracion.json`

La interfaz lo crea y actualiza sola; no hace falta editarlo a mano. Si se borra, se vuelve a crear con estos valores por defecto.

| Clave | Unidad | Por defecto | Significado |
|---|---|---|---|
| `confianza` | 0–1 | 0.50 | Confianza mínima del modelo |
| `esp32` | texto | vacío | IP del ESP32 clasificador (también admite `IP:puerto`) |
| `tiempo_minimo` | s | 2.0 | Tiempo mínimo entre objetos enviados |
| `cuadros_confirmar` | cuadros | 3 | Cuadros seguidos para confirmar un material |
| `esperar_vacio` | sí/no | true | Esperar a que la zona quede vacía antes de otro envío |
| `validez_camara` | ms | 15000 | Tiempo máximo desde que la cámara reconoce un objeto hasta que pasa el IR |
| `espera_sensores` | ms | 3000 | Tiempo máximo desde el IR hasta que el objeto llega a algún sensor |
| `confirmacion_sensores` | ms | 150 | Espera tras el primer sensor por si el inductivo también se activa |
| `compuertas[].material` | `metal` / `paper` / `plastic` | 1: metal, 2: paper, 3: plastic | Material de cada compuerta |
| `compuertas[].reposo` | grados | 90 | Ángulo de reposo |
| `compuertas[].activo` | grados | 30 | Ángulo que desvía el objeto |
| `compuertas[].retardo_camara` | ms | 2000 / 2500 / 3000 | Espera desde que la cámara reconoce el objeto |
| `compuertas[].retardo_sensor` | ms | 800 / 1300 / 1800 | Espera desde que se activa el primer sensor |
| `compuertas[].abierta` | ms | 1200 | Tiempo en posición activa |

La IP de la **ESP32-CAM** no se guarda en este archivo: se escribe cada vez en el campo **Cámara**.

---

## Anexo B. Red y puertos

| Equipo | Puerto | Uso |
|---|---|---|
| ESP32-CAM | 80 | Página, `/foto` y `/flash` |
| ESP32-CAM | 81 | `/stream` (video). **Un solo cliente a la vez** |
| ESP32 clasificador | 3333 | Órdenes y eventos entre la PC y el ESP32. **Un solo cliente a la vez** |
| PC | 47613 (solo local) | Evita abrir la interfaz dos veces |

- Los tres equipos deben estar en la **misma red de 2,4 GHz**.
- Si la red bloquea la comunicación entre dispositivos (aislamiento de clientes, común en redes de invitados), la PC no podrá conectarse a la cámara ni al ESP32.

---

## Anexo C. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| "No se pudo abrir http://…:81/stream" con la cámara encendida | Otro programa tiene el stream: el navegador u otra ventana de la interfaz | Cierra las pestañas del navegador con el video y cualquier otra ventana de la interfaz. Si sigue, pulsa RST en la ESP32-CAM |
| "La interfaz ya está abierta en otra ventana" | Hay otra interfaz abierta, quizá minimizada | Ciérrala y vuelve a abrir |
| "No se pudo conectar con <IP>" (ESP32) | IP incorrecta, ESP32 apagado o en otra red | Revisa la IP en la LCD y que la PC esté en la misma red |
| "<Material> no se puede enviar al ESP32" | El modelo tiene una clase distinta de metal, papel o plástico | Usa `best_materiales.pt` o `best_v2.pt`, o un modelo con esas clases |
| Una compuerta se abre y se cierra al instante, o no se mueve | El ESP32 tiene un sketch antiguo | Sube el sketch actual y comprueba en el registro las líneas `ESP32 guardó compuerta…` |
| Se mueven dos compuertas para un mismo objeto | La validez es menor que el tiempo de la cámara al IR | Sube la **validez del resultado de cámara** |
| Todo sale NO IDENTIFICADO por sensores | Los objetos tardan más que la espera máxima, o los niveles de los sensores están invertidos | Sube la **espera máxima**; comprueba los sensores con `S` (etapa 3.3) |
| Las latas salen como plástico o papel | El capacitivo se activa antes que el inductivo | Sube la **confirmación entre sensores**, o acerca el inductivo al inicio del tramo de sensores |
| El ESP32 se reinicia al mover los servos | Los servos toman corriente del ESP32 | Fuente externa para los servos con GND común |
| La LCD no muestra nada o solo cuadros | Dirección o contraste | Prueba `LCD_DIRECCION = 0x3F` y gira el potenciómetro del módulo I2C |
| El video va lento | CPU ocupada o cámara con poca luz | Cierra otros programas y mejora la iluminación |
