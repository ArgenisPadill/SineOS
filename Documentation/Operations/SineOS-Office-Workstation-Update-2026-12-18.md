# Estado operativo local de SineOS Office y Podman — 2026-12-18

**Estado:** registro del entorno de una laptop, no certificación del piloto.  
**Alcance:** refleja cambios solicitados por el usuario y una captura de solo lectura de Podman del 18-12-2026. El congelamiento y las limitaciones del piloto permanecen vigentes.

## Acceso a Office

- El usuario trabaja desde la ventana de escritorio completa de Windows 11 mediante FreeRDP.
- Se retiraron de Debian los lanzadores individuales de Word, Excel y PowerPoint y se conserva el acceso directo al escritorio de Windows.
- Se mantienen los accesos directos de LibreOffice y ONLYOFFICE en Debian.
- Se quitó la aplicación web de Google Meet instalada en Chromium; Chromium permanece instalado.
- El usuario ejecutó una limpieza de aplicaciones dentro de Windows. No se capturó la lista exacta de aplicaciones seleccionadas ni se midieron recursos antes/después.

## Recursos y contenedores Windows

- La máquina Windows permanece configurada con 4 GiB de memoria invitada y 2 CPU; el contenedor Podman tiene un límite de 2 vCPU.
- Se retiraron de Podman tres contenedores Windows de recuperación detenidos. Sus carpetas de discos de recuperación se conservaron.
- En la consulta `podman ps -a` del 18-12-2026 solo apareció un contenedor Windows: `sineos-office-windows`. Estaba detenido (`Exited (0)`) en el momento de la captura.
- La evidencia anterior no valida que Windows haya arrancado, que Office funcione en esta sesión o que los recursos sean suficientes.

## Cámara y audio por FreeRDP

El lanzador local de escritorio se actualizó para solicitar estos canales al conectar:

- audio de salida: `/sound:sys:alsa`;
- micrófono: `/microphone:sys:alsa`;
- cámara: `/dvc:rdpecam`;
- redirección de audio: `/audio-mode:redirect`.

Debian detectó dispositivos de cámara y una fuente de micrófono. Esto solo confirma detección en el host. La cámara, el micrófono y el audio todavía requieren una comprobación dentro de Windows después de guardar documentos, desconectar el escritorio remoto y volver a conectarse.

El adaptador Bluetooth interno de la laptop no se ha pasado a Windows. Windows no puede usarlo hasta configurar un paso USB en Podman y reiniciar el contenedor; en ese caso el host Debian compartiría el adaptador con el invitado.

## Inventario Podman observado

En la misma consulta de solo lectura, PostgreSQL, Open WebUI y el contenedor principal de Stirling PDF aparecieron detenidos (`Exited (0)`). No se encontró un contenedor de Uptime Kuma. Uptime Kuma fue retirado después de esta captura y ya no forma parte de la instalación vigente. También apareció un contenedor auxiliar detenido de pruebas de Stirling; no se considera un servicio activo.

## Límites del registro

- No se publicaron credenciales, rutas privadas, archivos de disco, datos de usuario ni logs.
- La redirección de cámara/audio quedó configurada, pero su funcionamiento en Windows sigue **PENDING**.
- El ahorro de recursos de la limpieza de Windows no se midió.
- El Bluetooth no está configurado.
- Este registro no cierra issues, no altera el roadmap ni certifica/descongela el piloto Office.


## Actualización verificada — 2026-12-19

Esta actualización registra cambios posteriores al corte del 18-12 sin modificar la decisión de que el piloto sigue siendo local, opcional y no certificado.

### Windows en Podman para el trabajo académico

- La configuración activa del invitado Windows quedó en **8 GiB de RAM, 4 CPU, límite Podman de 4 CPU, GPU Helios activada, 2 GiB de VRAM y 1920×1080**. El archivo Compose local sigue fuera del repositorio y no se versionan secretos.
- Tras actualizar el host a Debian 13 kernel **7.3.4** desde Trixie Backports, el registro de Podman confirmó **hardware rendering enabled** para Intel Iris Xe (TigerLake-LP GT2), driver i915, renderer Mesa 26.1.6 y nodo /dev/dri/renderD128; Windows inició correctamente.
- **Pendiente de prueba real:** Solid Edge y Teams simultáneos, uso de cámara/micrófono durante una llamada y rendimiento con modelos de clase. Esta verificación no certifica compatibilidad CAD ni desempeño sostenido.

### Kernel y entradas de arranque del host

- Se instaló el kernel 7.3.4 de Trixie Backports conservando **6.12.122** como respaldo; se retiraron los paquetes de 6.12.107, 6.12.118 y 6.12.121, con 562 MB liberados. El host arrancó en 7.3.4.
- Se quitaron del firmware las entradas obsoletas Fedora y las dos entradas UEFI duplicadas de Windows; se conservó Debian como única entrada. Después del reinicio, el usuario confirmó que el aviso EFI dejó de aparecer.
- Estas son observaciones del equipo personal y no forman una instalación reproducible de SineOS. Windows se ejecuta dentro de Podman; no se usa una instalación Windows de arranque dual.

### Respaldo externo

El respaldo validado de la noche del 18-12-2026 ya está registrado como última copia vigente en [Backup-Status.md](../Recovery/Backup-Status.md): etiqueta SineOsBackups-181226-2303, snapshot a0feef40, evento 1a6c7143f747641eefe2498732feae520d6a67eb y sincronización GitHub validada. Este registro confirma el estado del backup en esa fecha; no afirma que incluya cambios hechos el 19-12.
