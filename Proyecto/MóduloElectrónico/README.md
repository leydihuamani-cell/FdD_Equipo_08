# Módulo Electrónico – SELECTA

## 1. Introducción

El módulo electrónico de SELECTA comprende el diseño y la integración de sensores, actuadores y sistemas de control destinados a la detección, identificación y clasificación automatizada de residuos sólidos.

Para el desarrollo de los esquemáticos electrónicos se utilizó la plataforma EasyEDA, considerando el microcontrolador ESP32 como unidad principal de procesamiento y control.

## 2. Desarrollo del diseño electrónico

### V1.0 – Diseño electrónico inicial

**Fecha:** 28 de octubre de 2026.

Esta versión comprende el diseño de la arquitectura electrónica inicial y las conexiones necesarias para la adquisición de información mediante sensores.

**Componentes considerados:**

- Microcontrolador ESP32.
- Sensor ultrasónico HC-SR04.
- Sensor inductivo LJ12A3-4-Z/BX.
- Sensor infrarrojo.
- Sensor de gas MQ-2.
- Módulo de pesaje HX711.
- Resistencias y conexiones de alimentación.

### V2.0 – Diseño de los sistemas de control y accionamiento

**Fecha:** 4 de noviembre de 2026.

El diseño electrónico contempla la integración de sistemas de accionamiento, alimentación y comunicación con el usuario.

**Componentes considerados:**

- Microcontrolador ESP32.
- Sensores de detección.
- Servomotor MG996R.
- Driver L298N para el control del motor DC.
- Pantalla LCD con comunicación I2C.
- Módulo semáforo LED.
- Regulador de voltaje de 12 V a 5 V.
- Sistema de alimentación y conexiones eléctricas.

### V3.0 – Diseño electrónico integrado

**Fecha:** 18 de noviembre de 2026.

Esta versión comprende la distribución de las conexiones electrónicas necesarias para integrar los mecanismos de identificación, transporte y clasificación de residuos.

**Elementos del diseño:**

- Microcontrolador ESP32.
- Sensores capacitivos, inductivo e infrarrojo.
- Sensores ultrasónicos y de gas.
- Módulo de pesaje HX711.
- Conexiones para cinco servomotores.
- Motor DC y controlador.
- Pantalla LCD 16 × 2 con comunicación I2C.
- Interruptor de encendido y apagado.
- Reguladores de voltaje.
- Borneras y conexiones eléctricas.

### VFINAL – Diseño electrónico definitivo

El diseño electrónico final de SELECTA está orientado al funcionamiento integrado del sistema de reconocimiento, transporte y clasificación automatizada de residuos sólidos.

**Componentes principales:**

- Microcontrolador ESP32.
- Cámara ESP32-CAM.
- Dos sensores capacitivos.
- Un sensor inductivo.
- Un sensor infrarrojo.
- Tres servomotores.
- Motor DC.
- Pantalla LCD.
- Dos reguladores de voltaje.
- Sistema de alimentación y conexiones eléctricas.

La arquitectura electrónica permite coordinar el reconocimiento de materiales mediante visión artificial, la adquisición de señales
