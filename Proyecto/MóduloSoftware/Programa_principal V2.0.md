# Programa principal – V2.0

## Control electrónico mediante ESP32 principal

> Reconstrucción documental por etapas a partir del código integrado recuperado. No constituye una copia histórica independiente ni acredita que esta etapa se haya probado por separado. Los fragmentos son extractos del código disponible; no son programas autónomos.

**Objetivo:** incorporar un segundo microcontrolador para atender entradas de sensores, gestionar tres compuertas mediante servomotores y mostrar estados en una LCD I2C.

Se conserva el módulo de cámara descrito en [V1.0](./Programa_principal%20V1.0.md). El firmware completo de referencia es [clasificadorESP32.ino](./Source%20code/deteccionMateriales/esp32/clasificadorESP32/clasificadorESP32.ino).

### 1. Ciclo de control

```cpp
void loop() {
  while (Serial.available()) acumular(Serial.read(), bufferSerial, largoSerial);
  atenderRed();
  revisarSensores();
  actualizarCompuertas();
}
```
### 2. Decisión y accionamiento

El firmware recuperado asigna la compuerta, programa el movimiento y emite un evento `PASO`. También contempla la categoría no identificada. Fragmento original:

```cpp
void decidir(uint8_t material, const char *origen, unsigned long desde) {
  int compuerta = material == NINGUNO ? -1 : compuertaDe(material);
  contador[material == NINGUNO ? 3 : material]++;
  if (compuerta >= 0) {
    Compuerta &c = compuertas[compuerta];
    bool porCamara = strcmp(origen, "CAMARA") == 0;
    programarCompuerta(compuerta, desde, porCamara ? c.retardoCamara : c.retardoSensor);
  }
  String codigo = material == NINGUNO ? String("X") : String(CODIGOS[material]);
  decir(String("PASO,") + origen + "," + codigo + "," + String(compuerta + 1));
  if (material == NINGUNO) {
    pantallaResultado("NO IDENTIFICADO");
  } else {
    String texto = String(NOMBRES[material]) + (strcmp(origen, "CAMARA") == 0 ? "-camara" : "-sensor");
    pantallaResultado(texto);
  }
  pantallaEstado("Esperando objeto");
  pantallaExtra();
}
```
### 3. Clasificación de respaldo

La lógica de sensores considera el inductivo para metal y el orden de detección de los dos capacitivos para papel o plástico. El infrarrojo interviene en el seguimiento del objeto. La LCD se comunica mediante I2C; el firmware escucha comandos TCP en el puerto 3333 y atiende también la entrada serie.

**Alcance:** el firmware completo ya incluye funciones de etapas posteriores; aquí solo se documenta la parte de control. No se modificaron sus pines ni tiempos, ni se acredita el cableado físico. En el código recuperado no se observan rutinas de lectura de llenado, humo o pesaje, ni control explícito del motor DC.
