# Interfaz de usuario – VFINAL

## SELECTA – Gestión Inteligente de Residuos

La interfaz recuperada es una aplicación web progresiva (PWA) desarrollada con React, TypeScript, Vite y Tailwind. No corresponde a MIT App Inventor. Se utiliza el nombre APP WEB para representar la tecnología realmente empleada.

- [Código fuente de la aplicación](./Source%20code/web/)
- [Guía de la aplicación](./Source%20code/web/README.md)
- [Interfaz principal App.tsx](./Source%20code/web/src/App.tsx)
- [Servicio de conexión local](./Source%20code/web/src/services/local.ts)

## Acceso local

**No se dispone de una URL pública confirmada.** El enlace de desarrollo es `http://localhost:5173` si Vite utiliza su puerto predeterminado. Desde el celular debe usarse la dirección Network que Vite muestra en la terminal, conectado a la misma red de confianza que la computadora. Para acceso desde el celular, habilitar el servidor únicamente en una red de confianza y comprobar el firewall. El código QR local se genera desde Ajustes cuando se identifica la dirección de red.

## Iniciar la aplicación

Con `interfazMateriales.py` abierto y el puente de monitoreo activo, abrir otra terminal dentro de `Source code/web`:

```bash
npm install
npm run build
npm run dev -- --host 0.0.0.0
```

En Windows, si PowerShell bloquea npm, se puede ejecutar `npm.cmd` en lugar de `npm`. Seleccionar Hardware real en Ajustes para consultar los eventos del puente Python. El modo demostración usa datos simulados. El puente escucha en `127.0.0.1:8765`; Vite consulta `/api/selecta/snapshot`.

## Variables disponibles

- Categoría de clasificación y conteo de decisiones de la sesión.
- Registro de eventos y estado de conexión reportado.
- Nivel de llenado, humo y pesaje: no hay lecturas reales en el paquete recuperado. Las visualizaciones de demostración no son resultados experimentales.

La compilación y el acceso desde otros dispositivos deben verificarse en la computadora del equipo. La aplicación no controla el hardware.
