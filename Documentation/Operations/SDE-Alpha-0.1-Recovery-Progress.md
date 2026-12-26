# SDE Alpha 0.1 — Avance de recuperación

**Estado:** checkpoint verificado; wallpaper, acento GTK/panel, launcher, notificaciones y Picom aplicados en el host con pruebas por componente; transacción nativa de escala revertida automáticamente.
**Alcance:** apariencia de usuario XFCE en incrementos reversibles. Seguridad #2 sigue abierta; no se modificaron LightDM, sesión de login, red, energía ni hardware.
**Gate de Seguridad #2:** sigue pendiente; excepción temporal limitada autorizada por el usuario el 19-12-2026 y registrada en [Project-Roadmap](Project-Roadmap.md).

## Baseline observado

- Debian 13 (Trixie), XFCE 4.20.2, `xfce4-panel` 4.20.4 y LightDM 1.32.
- Las preferencias de usuario muestran Arc-Dark, Papirus-Dark, Noto Sans 11, JetBrains Mono 11 y dos fondos configurados.
- `sineos-xfce-macos.sh` v4.0.0 informa `Aplicado: no` porque falta su marcador, aunque los archivos XML contienen la configuración descrita arriba; no se asume que ese diseño esté activo.
- La lectura autorizada de solo lectura de la sesión confirmó tema Arc-Dark, iconos Papirus-Dark, fuentes Noto Sans 11/JetBrains Mono 11, dos paneles XFCE (30/56 px), procesos `xfwm4`, `xfce4-panel`, `xfdesktop` y `light-locker`; LightDM está activo.
- Xrandr reporta eDP-1 conectado a 1920×1080 a 60,02 Hz y DP-1/HDMI-1 desconectados. Esta lectura confirma valores y procesos, pero no sustituye la aceptación visual del usuario ni prueba una sesión después de cambios.
- Wallpaper previo del eDP-1: `~/Imágenes/Wallpapers/triangulo-con-planetas_3840x2160_xtrafondos.com.jpg`.
- Inter no está disponible; XFCE conserva Noto Sans 11 como fallback y JetBrains Mono 11. El cursor ya usaba `breeze_cursors`; no se dejó ningún cambio de cursor.

## Checkpoint pre-SDE

Ruta local: `~/.local/state/sineos-desktop/recovery/pre-sde/`.

- Directorio: permisos `0700`, propiedad del usuario `argenis`.
- Contenido: 90 entradas de archivos/directorios/enlaces, unos 1.9 MB.
- Copiados: XFCE, LightDM, TLP, autostart de usuario/sistema, pantallas, asociaciones, GTK y los dos fondos referenciados.
- Ausentes y registrados como tales: configuración Picom; archivo `/etc/default/tlp`.
- El respaldo local no está cifrado; su acceso queda limitado por los permisos del directorio. No incluye contraseñas, tokens ni llaves privadas.

## Evidencia

| Criterio | Estado | Evidencia |
|---|---|---|
| Manifiesto y estructura | PASS | `verify`: 72 archivos/enlaces comprobados; componentes requeridos presentes. |
| Integridad SHA-256 | PASS | `verify` aprobó; una copia temporal alterada fue rechazada por el verificador y el checkpoint original volvió a aprobar. |
| Restauración en seco | PASS | `restore pre-sde --dry-run`: 0 acciones necesarias y 0 conflictos; no modificó archivos. |
| Estado vivo pre-SDE | PASS (solo lectura) | XFCE/LightDM activos; tema, paneles y eDP-1 observados; el dry-run reciente sigue en 0 acciones y 0 conflictos. |
| Copia restaurada aislada | PASS | Se copiaron las entradas a `/tmp`, se compararon hashes y se retiró el área temporal al terminar. |
| Restauración del host | PENDING | No se restauró ni reinició la sesión XFCE activa. |
| Interrupción/reanudación aislada | PASS | Interrupción simulada tras 5/90 entradas; segunda ejecución reanudó y validó 90/90 archivos, enlaces y directorios. El diario `restore-state.json` quedó en `complete`; diarios inválidos y padres enlazados se rechazan. |
| Modelo ownership aislado | PASS parcial | Flujo `ownership-apply`→`ownership-rollback` ensayado: guarda/restaura baseline de `owned`, revierte `managed-block` y deja intacto `observed`. |
| Conflictos en ensayo aislado | PASS parcial | `ownership-check` detecta cambios sin escribir; rollback guarda snapshot; conflicto menor continúa, importante/crítico detiene la fase; rutas fuera del root se rechazan. También se comprobó restaurar un bloque previo conservando ediciones externas y rechazar marcadores incompletos. |
| Suite aislada reproducible | PASS | 9 pruebas de aceptación en `Scripts/Desktop/test_sineos_desktop_recovery.py`: ownership/uninstall, bloques administrados, conflictos, límites de rutas, journal, reanudación y protección contra enlaces simbólicos. |
| Integridad del repositorio tras incrementos de escritorio | PASS | 9 pruebas de recuperación; `bash -n`/`sh -n` para scripts de escritorio; validación de archivos `.desktop`; GTK 3 aceptó el CSS de notificaciones; `git diff --check` limpio. |
| Smoke test de recuperación en host | PASS (alcance limitado) | El usuario autorizó archivos descartables bajo su estado local. Se restauró un archivo de prueba, se eliminó uno creado, se conservó `observed` y se preservó/snapshot un conflicto manual; el directorio temporal se limpió. XFCE/LightDM no se tocaron. |
| Wallpaper SDE en eDP-1 | PASS técnico | XFConf aceptó la ruta del asset SDE y `xfdesktop --reload` terminó correctamente; se modificó solo `/backdrop/screen0/monitoreDP-1/workspace0/last-image`. |
| Rollback real del wallpaper | PASS | `wallpaper-rollback` restauró la ruta previa, verificó el checkpoint SHA-256 y retiró el asset SDE; después se reaplicó con el CLI. Estado final: `applied`. |
| Acento SDE de panel y GTK | PASS técnico | GTK 3 aceptó el CSS; hover/selección del panel, selección de texto y botones sugeridos usan los tokens azul/cian. El panel se reinició y reapareció; rollback restauró exactamente el CSS previo y se reaplicó. |
| Perfil Picom Alpha 0.1 | PASS EN ENSAYO REAL Y ROLLBACK | El usuario informó que el ensayo temporal Picom se aplicó. Después de 45 s, `status` reportó `No hay ensayo Picom activo`, `XFWM compositing: true` y `Picom PID: ausente`; después se instaló el perfil persistente con autostart. |
| Picom persistente | PASS TRAS REINICIO DE SESIÓN | El usuario cerró e inició sesión, luego `status` reportó `Picom SDE persistente: instalado`, `XFWM compositing: false`, Picom PID 65744. El autostart y el único compositor activo se mantuvieron al iniciar la sesión. |
| Acceso a Pantallas | PASS OBSERVADO | La captura enviada por el usuario muestra abierta la ventana XFCE **Pantalla** tras probar Super+P. La pantalla Portátil aparece a 1920×1080, 60,02 Hz, escala 1,00; Aplicar estaba desactivado. No se alteró la resolución. |
| Reversión temporizada de pantalla | PASS ROLLBACK; ESCALA FRACCIONAL NO ACEPTADA | El usuario subió temporalmente la escala desde 1,00, observó texto/imagen borrosos y dejó expirar la confirmación; XFCE restauró la escala anterior. Se conserva 1,00 para este panel. La validación de HDMI/monitores externos queda expresamente diferida a una futura disponibilidad de monitor y cable. |
| Tema de notificaciones SDE | PASS VISUAL REPORTADO | El usuario instaló/seleccionó el tema independiente SineOS en XFCE y reportó que se ve bien. GTK 3 aceptó el CSS; instalación y rollback pasaron en home temporal. |
| Área segura de notificaciones | PASS VISUAL REPORTADO | El usuario probó una notificación y confirmó que abajo a la izquierda es visible y se ve bien. La posición permanece aplicada; el valor anterior sigue disponible mediante el rollback del script. |
| Launcher Rofi | PASS FUNCIONAL BÁSICO | El usuario informó que instaló Rofi desde Debian Trixie, asignó Super+R a `/bin/sh /home/argenis/Workspace/SineOS/Scripts/Desktop/sineos-launcher`, lo abrió y lanzó Chrome desde el menú. También confirmó que Super+R sigue abriendo Rofi con Picom activo. El tema SDE se carga desde el repositorio; Appfinder queda como fallback. |
| Entradas del launcher por usuario | PASS FUNCIONAL REPORTADO | El usuario confirmó que Rofi abre Configuración y Pantallas, abre Documentos, Descargas y Espacio de trabajo, y que **SineOS — Bloquear pantalla** bloquea la sesión. `~/.local/state/sineos-desktop/launcher-user/manifest.tsv` registra la instalación. |
| Interacción visual restante | EN PROGRESO; BASE XFCE INVENTARIADA | Lectura de configuración (solo lectura): el panel inferior contiene el plugin Docklike; XFWM tiene ajuste a bordes activado (`snap_to_border=true`, ancho 10), ajuste a otras ventanas desactivado, cuatro espacios de trabajo y el compositor XFWM desactivado mientras Picom está instalado. Esto confirma componentes base, no la apariencia ni todos sus estados. Faltan validar Docklike (abierta/activa/minimizada/múltiples/atención), Snap Preview, OSD, Reduced Motion, fullscreen/maximizado, Safe Areas y matriz de diálogos/CSD/SSD. |
| Estilo del dock | ACEPTADO POR EL USUARIO | Se aumentó el crecimiento del botón a 54→76 px y el panel a 84 px; se reforzaron brillo, elevación y rebote conservando los iconos. El helper informó CSS actualizado, el panel quedó en 84 px y el usuario confirmó que el resultado ya se siente perfecto. Picom `xrender` da transparencia sin desenfoque real. |
| Panel superior | GLASS APLICADO; ACEPTACIÓN VISUAL PENDIENTE | Se añadió fondo translúcido con brillo y borde inferior tenue, limitado a panel-1; los controles reciben un hover ligero. Se guardó el CSS previo y hay rollback aislado. La configuración RGBA, tamaño y lista de plugins no se tocaron. Falta que el usuario confirme contraste y apariencia. Picom `xrender` no proporciona desenfoque real. |
| Comprobación desde el entorno de trabajo | LIMITADA | El helper confirmó el CSS actualizado, el tamaño de panel en 84 px y el reinicio del panel. Esta sesión de herramientas no puede consultar XFConf fuera de la ejecución autorizada del helper, por lo que otras propiedades vivas siguen sin verificarse aquí. |
| Estado XFCE leído al cierre (solo lectura) | PASS DE CONFIGURACIÓN | Los XML actuales reportan tema de notificaciones SineOS en bottom-left, XFWM compositing false y atajos Super+R al launcher y Super+P a `xfce4-display-settings --minimal`. Existen autostart y manifiesto de Picom. No se escribió sobre los archivos. |
| Rollback de otros componentes XFCE/LightDM tras cambios SDE | PENDING | Se probaron wallpaper, acento CSS y Picom. No se modificaron ni probaron temas completos, disposición de paneles, login/LightDM u otros componentes. |
| Rollback global real del escritorio | PENDING | Hay rollback real por componente (wallpaper/acento) y restauración XFWM desde Picom. No se ha ensayado una reversión integral del escritorio activo ni restauración completa pre-SDE. |

## Matriz para cerrar interacción visual

Estas comprobaciones quedan preparadas para la siguiente sesión visual. Se harán sobre la pantalla interna y conservando la resolución y escala actuales; no requieren conectar una pantalla externa.

| Área | Evidencia disponible | Criterio de aceptación pendiente |
|---|---|---|
| Docklike | El plugin está incluido en el panel inferior; la lista de ventanas XFCE sigue disponible en el panel superior. | Observar ventanas abierta, activa, minimizada, dos ventanas de la misma app y solicitud de atención; comprobar que cada estado se distingue sin depender solo del color. |
| Panel superior | CSS glass aplicado; lista de plugins y RGBA original conservados. | Confirmar legibilidad, hover/activo y separación en menú, tareas, espacios, bandeja y reloj. Validar Safe Areas sin mover controles de sistema por inferencia. |
| Ajuste de ventanas | XFWM tiene `snap_to_border=true`, `snap_width=10` y `tile_on_move=true`; no ajusta a otras ventanas. | Arrastrar una ventana por su barra de título hacia los bordes y esquinas; observar si XFWM presenta el área destino antes de soltar. La configuración está habilitada, pero el overlay sigue pendiente de aceptación visual. |
| Maximizado / pantalla completa | Picom usa sombras suaves, sin fade, y permite desredirección de fullscreen. | Comparar una ventana normal, maximizada y fullscreen; confirmar que no quedan sombras/radios inútiles, títulos o paneles superpuestos y que vídeo/presentación no sufre efectos molestos. |
| OSD y Safe Areas | Notificaciones están en bottom-left, visibilidad confirmada por el usuario; Rofi y Super+P ya abren. | Probar volumen/brillo, cambio de espacio y pantalla, Rofi y notificaciones; verificar que cada overlay aparece completo y que dos avisos no se tapan. OSD SDE dedicado continúa pendiente. |
| Reduced Motion | Picom mantiene `fading=false`; no hay evidencia de una preferencia global SDE instalada. | Verificar transiciones de workspace, Rofi, panel, notificación y avisos; definir y aplicar un control único que reduzca movimiento de forma coherente y reversible. |
| CSD/SSD y diálogos | La base usa XFWM/Arc-Dark; no existe una matriz de aplicaciones aceptada en esta tanda. | Probar GTK3, GTK4/libadwaita, Qt, Chromium/Electron y diálogos de abrir/guardar/autenticación; anotar doble título, botones repetidos, recorte y legibilidad. |

## Validación diferida

Por decisión del usuario, la certificación de HDMI/DisplayPort y topologías con monitores externos queda fuera de esta tanda. Se mantiene como pendiente de hardware futuro, no como bloqueo para los cambios del escritorio interno ya validados.

## Implementación inicial

El CLI [`sineos-desktop-recovery.py`](../../Scripts/Desktop/sineos-desktop-recovery.py) permite crear el checkpoint, verificar sus metadatos y hashes, simular la restauración hacia las rutas originales y ensayar una copia aislada mediante `--target`. El checkpoint se crea una sola vez; el comando se niega a sobrescribirlo.

La copia aislada valida archivos, enlaces y reanudación mediante `restore-state.json`. La suite de nueve pruebas pasa. En el host se comprobaron rollback/reaplicación de wallpaper y CSS; launcher y accesos; Picom temporal, rollback, inicio automático y persistencia tras reiniciar sesión; tema y posición de notificaciones; y rollback temporizado de escala. Se conservan Arc-Dark, Papirus-Dark, Noto Sans y la escala 1,00. Login/LightDM y rollback global quedan pendientes; pantallas externas se difieren por decisión del usuario.

## Límite de la excepción

La excepción ampliada permite seguir con la apariencia XFCE de usuario mientras Seguridad #2 permanece pendiente, mediante incrementos con checkpoint y rollback probado. No cubre LightDM/login, configuración root del sistema, red, energía ni hardware. SDE 1.0 no se certifica; la aceptación visual del usuario y las fases fuera de este alcance siguen pendientes.


## Cierre visual — 25-12-2026

- Se retiró el aro azul brillante después de la revisión del usuario. El perfil Picom conserva sombras neutras negras, esquinas y los demás valores del perfil Alpha 0.1. Se reinició Picom y se comprobó que el proceso arrancó.
- La configuración del perfil en `Scripts/Desktop/sineos-picom-alpha-01.conf` refleja el color final. El inicio automático sigue utilizando ese perfil.
- El acceso de escritorio a la carpeta compartida con Windows se comprobó mediante la apertura de la ruta existente. El enlace es local al equipo y apunta a la carpeta compartida de SineOS Office.
- Los scripts de escritorio se conservan junto con su documentación y mecanismos de reversión. La aceptación visual pendiente indicada en la matriz sigue pendiente. La retirada del aro no certifica SDE 1.0.
