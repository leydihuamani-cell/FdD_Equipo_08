# Módulo Electrónico – SELECTA

## 1. Introducción

El módulo electrónico de SELECTA está encargado de controlar la detección, identificación, pesaje y clasificación automatizada de residuos sólidos mediante la integración de sensores, actuadores y sistemas de control.

Para el desarrollo de los esquemáticos electrónicos se utilizó la plataforma EasyEDA, considerando al microcontrolador ESP32 como unidad principal de procesamiento y control.

Durante el desarrollo del proyecto se realizaron modificaciones progresivas a partir de las necesidades del prototipo y las observaciones de los docentes.

## 2. Evolución del diseño electrónico

### V1.0 – Diseño electrónico inicial

**Fecha:** 28 de octubre de 2026.

La primera versión se centró en la integración de los sensores necesarios para la detección de residuos y la adquisición de información.

**Componentes incorporados:**

- Microcontrolador ESP32.
- Sensor ultrasónico HC-SR04.
- Sensor inductivo LJ12A3-4-Z/BX.
- Sensor infrarrojo.
- Sensor de gas MQ-2.
- Módulo de pesaje HX711.
- Resistencias y conexiones de alimentación.

Esta versión permitió establecer la arquitectura electrónica inicial y definir las conexiones entre los sensores y el microcontrolador.

[Consultar esquemático V1.0](./V1.0/Esquem%C3%A1tico%20V1.0.pdf)

### V2.0 – Incorporación de actuadores y sistemas de control

**Fecha:** 4 de noviembre de 2026.

En esta segunda versión se amplió el diseño electrónico para incorporar los componentes necesarios para el accionamiento de los mecanismos y la interacción con el usuario.

**Principales mejoras:**

- Incorporación de un servomotor MG996R.
- Incorporación del driver L298N para el control del motor DC.
- Incorporación de una pantalla LCD con comunicación I2C.
- Incorporación de un módulo semáforo LED.
- Implementación de un regulador de voltaje de 12 V a 5 V.
- Modificación de las conexiones del sensor inductivo.
- Redistribución de las conexiones del microcontrolador ESP32.

Estas modificaciones permitieron ampliar las funciones del sistema, pasando de una arquitectura enfocada en la detección a una propuesta que integra mecanismos de accionamiento y señalización.

[Consultar esquemático V2.0](./V2.0/Esquem%C3%A1tico%20V2.0.pdf)

### V3.0 – Ampliación e integración electrónica

**Fecha:** 18 de noviembre de 2026.

La tercera versión incorporó nuevos componentes y conexiones considerando las necesidades del diseño mecánico y del proceso automatizado de clasificación.

**Principales mejoras:**

- Incorporación de dos sensores capacitivos.
- Ampliación de las conexiones de uno a cinco servomotores.
- Incorporación de un interruptor de encendido y apagado.
- Reorganización de los bloques electrónicos.
- Actualización de las conexiones del ESP32.
- Especificación de una pantalla LCD 16x2 con comunicación I2C.
- Incorporación de borneras para representar las conexiones de diversos componentes.

Esta versión constituye una etapa avanzada de integración entre los módulos electrónico y mecánico del proyecto.

[Consultar esquemático V3.0](./V3.0/Esquem%C3%A1tico%20V3.0.pdf)

### VFINAL – Diseño electrónico definitivo

La versión final reunirá las conexiones electrónicas correspondientes a los componentes utilizados en el prototipo definitivo de SELECTA.

**Estado:** Pendiente de incorporación del esquemático definitivo.

## 3. Cuadro comparativo de versiones

| Característica | V1.0 | V2.0 | V3.0 |
|---|:---:|:---:|:---:|
| ESP32 | Sí | Sí | Sí |
| Sensor ultrasónico | Sí | Sí | Sí |
| Sensor inductivo | Sí | Sí | Sí |
| Sensor infrarrojo | Sí | Sí | Sí |
| Sensor de gas MQ-2 | Sí | Sí | Sí |
| Módulo HX711 | Sí | Sí | Sí |
| Sensores capacitivos | No | No | 2 |
| Servomotores | No | 1 | 5 |
| Driver L298N | No | Sí | Sí |
| Pantalla LCD | No | Sí | Sí |
| Semáforo LED | No | Sí | Sí |
| Regulador de 12 V a 5 V | No | Sí | Sí |
| Interruptor de alimentación | No | No | Sí |

## 4. Herramientas utilizadas

- EasyEDA: diseño de esquemáticos electrónicos.
- ESP32: procesamiento y control de los componentes.
- Arduino IDE: programación y pruebas de funcionamiento.
- GitHub: documentación y registro de las versiones del proyecto.

## 5. Consideraciones sobre el control de versiones

Durante las primeras etapas del proyecto, las modificaciones se realizaron directamente sobre los archivos de trabajo en EasyEDA.

Las versiones presentadas en este repositorio fueron organizadas retrospectivamente a partir de los esquemáticos conservados durante el ciclo académico, respetando sus fechas originales.

La numeración utilizada en GitHub permite identificar cronológicamente las etapas de desarrollo del módulo electrónico.

## 6. Conclusión

La evolución del módulo electrónico evidencia la incorporación progresiva de sensores, actuadores y sistemas de control necesarios para el funcionamiento de SELECTA.

Las modificaciones realizadas permitieron desarrollar una arquitectura electrónica orientada a la integración de los sistemas de detección, pesaje, transporte, clasificación y señalización del prototipo.

---

**Proyecto SELECTA – Equipo 08**

Fundamentos de Diseño – 2026-2

Universidad Peruana Cayetano Heredia
