# Scripts de SineOS

Este directorio contiene automatizaciones versionadas que forman parte de la operación, diagnóstico, instalación o reproducibilidad de SineOS.

La política completa se encuentra en `Documentation/Architecture/Script-Standard.md`.

## Catálogo actual

| Componente | Archivo | Clasificación | Estado | Uso |
|---|---|---|---|---|
| Auditoría | `Audit/sineos-audit.sh` | Operativo recurrente | Activo | Diagnóstico de solo lectura de la plataforma SineOS |
| Salud trimestral | `Audit/sineos-health-audit.sh` | Operativo recurrente | Validado | Auditoría profunda de sistema, seguridad, actualizaciones, Git y contenedores |
| Escritorio XFCE | `Desktop/sineos-xfce-macos.sh` | Pilar / instalación | Activo | Instala, aplica, valida y restaura la configuración visual reproducible de XFCE |
| SDE Recovery | `Desktop/sineos-desktop-recovery.py` | Recuperación local | Alpha 0.1 parcial | Crea y verifica el checkpoint pre-SDE, simula restore y prueba una copia aislada; no restaura el host todavía |
| Open WebUI | `Monitoring/check-open-webui.sh` | Operativo bajo demanda | Activo | Comprueba el endpoint local y reporta su disponibilidad |
| PostgreSQL | `Monitoring/check-postgresql.sh` | Operativo bajo demanda | Activo | Comprueba PostgreSQL mediante `pg_isready` |
| NetworkPrivacy | `NetworkPrivacy/install-network-privacy.sh` | Pilar / instalación | Activo | Valida dependencias e integra SineOS Privacidad de red con XFCE |
| Mantenimiento | `Maintenance/install-sineos-maintenance.sh` | Pilar / instalación | Validado | Integra la app nativa, lanzador XFCE y timer de recordatorio |
| Mantenimiento | `Maintenance/run-health-audit-interactive.sh` | Operativo recurrente | Validado | Lanza la auditoría trimestral interactiva desde la app |
| Seguridad | `Security/sineos-secrets-audit.sh` | Operativo recurrente | Validado | Audita permisos, Git y Gitleaks sin mostrar secretos |

## Audit — sineos-audit.sh

### Propósito

Crear una fotografía diagnóstica del estado de SineOS sin modificar deliberadamente su configuración.

### Características

- solo lectura por diseño;
- revisa sistema operativo, hardware, Btrfs, APT, systemd, journal, red y seguridad;
- inspecciona Git, SSH y GitHub;
- inspecciona Podman y los contenedores SineOS;
- revisa PostgreSQL;
- revisa XFCE, audio, entrada, SMART y recursos;
- genera un reporte local.

### Observación actual

El script contiene rutas históricas basadas en `$HOME/Workspace/SineOS`. Antes de considerarlo totalmente portable debe migrarse a detección dinámica de la raíz del repositorio o a una variable configurada.

Los reportes están excluidos de Git.

### Frecuencia

Bajo demanda, antes y después de cambios importantes o durante diagnóstico.


## Salud trimestral — sineos-health-audit.sh

### Estado

Validado el 24-09-2026 con:

```text
21 OK
0 advertencias
0 errores
RESULTADO: OK
```

### Documentación

- `Documentation/Operations/Quarterly-Health.md`
- `Documentation/Operations/Health-Status.md`

## Desktop — sineos-xfce-macos.sh

### Propósito

Reproducir la configuración visual y funcional definida para XFCE en SineOS.

### Clasificación

Script pilar.

### Operaciones conocidas

```text
install
packages
apply
status
restore
help
```

### Características importantes

- instala dependencias soportadas;
- crea respaldo antes de modificar configuración;
- evita reconstruir innecesariamente el layout;
- puede restaurar el último respaldo;
- no modifica red, audio, Bluetooth, energía, kernel ni firmware;
- no utiliza `xfce4-panel --restart` por una incompatibilidad observada y documentada.

### Documentación

`Documentation/Operations/XFCE-Visual-Configuration.md`

## Desktop — sineos-desktop-recovery.py

### Propósito

Preparar la recuperación local previa a SDE antes de aplicar cambios en XFCE.

### Operaciones disponibles

```text
backup create
verify
restore pre-sde --dry-run
restore pre-sde --target <directorio-temporal>
ownership-record --root <root-aislado> --ledger <ownership.json> ...
ownership-apply --root <root-aislado> --ledger <ownership.json> ...
ownership-check --root <root-aislado> --ledger <ownership.json>
ownership-rollback --root <root-aislado> --ledger <ownership.json>
ownership-uninstall --root <root-aislado> --ledger <ownership.json>
ownership-host-smoke
wallpaper-status
wallpaper-apply
wallpaper-rollback
panel-accent-status
panel-accent-apply
panel-accent-rollback
```

El checkpoint se conserva en `~/.local/state/sineos-desktop/recovery/pre-sde/` con permisos `0700` y no se sobrescribe. La restauración aislada guarda `restore-state.json`, rechaza diarios dañados y rutas del destino con enlaces simbólicos, y valida tipo/hash de archivos, enlaces y directorios; puede reanudarse con el mismo `--target`, y `--stop-after N` simula una interrupción. Los destinos de prueba, ledger y archivos de entrada de ownership están restringidos a temporales del sistema y requieren una marca explícita. `ownership-host-smoke` es la excepción acotada autorizada: crea y elimina archivos descartables bajo `~/.local/state/sineos-desktop/recovery/host-validation/`, sin tocar XFCE/LightDM. La restauración hacia el escritorio activo, ownership privilegiado, resolución de conflictos y validación funcional siguen pendientes; este CLI no sustituye el gate de Seguridad #2 ni autoriza aplicar SDE.

El prototipo `ownership-apply` copia un archivo de prueba o instala un bloque delimitado, guarda el estado anterior y registra la propiedad en una operación. `ownership-record` permite registrar manualmente una entrada schema 1; para `owned` requiere declarar `--previous-absent` o entregar `--previous-copy`, `managed-block` requiere copia previa del bloque (vacía si aún no existía) y `observed` solo registra el hash actual. `ownership-check` compara el ledger con el estado actual sin escribir y devuelve código 1 si encuentra conflicto. `ownership-uninstall` aplica las mismas reglas seguras de restauración que rollback. Los comandos de ensayo exigen un root marcado; el smoke test de host también requiere su marca específica y solo usa un subdirectorio de estado descartable. `ownership-rollback` restaura lo propio, guarda snapshots antes de registrar conflictos y continúa tras conflictos menores. Detiene el proceso ante un conflicto importante o crítico; un validador de sesión aún no permite decidir si es seguro continuar tras conflictos importantes. Rechaza rutas fuera del root y entradas duplicadas. Este flujo no aplica todavía el diseño del escritorio ni recupera configuraciones XFCE/LightDM del host.

### Evidencia actual

`Documentation/Operations/SDE-Alpha-0.1-Recovery-Progress.md`

Para repetir los casos aislados de aceptación: `python3 Scripts/Desktop/test_sineos_desktop_recovery.py`.

El smoke test de host ejecutado y aprobado: `ownership-host-smoke`.

El incremento visual inicial usa el asset `Scripts/Desktop/sineos-sde-wallpaper-alpha-01.svg` y guarda el wallpaper anterior junto a `rollback.json` en `~/.local/state/sineos-desktop/checkpoints/alpha-0.1-wallpaper-01/`. `wallpaper-apply` y `wallpaper-rollback` verifican SHA-256 y solo cambian el wallpaper del eDP-1; si XFConf difiere del checkpoint, se niegan a sobrescribirlo.

`panel-accent-apply` añade al final de `~/.config/gtk-3.0/gtk.css` los tokens azul/cian SDE para estados hover/seleccionados del panel, selecciones de texto y botones de acción GTK. Conserva una copia anterior, reinicia el panel y verifica que reaparezca. `panel-accent-rollback` quita únicamente ese bloque y preserva el resto del CSS; si el bloque fue editado, registra el conflicto y no lo sobrescribe.

### Launcher Rofi (preparación Alpha 0.1)

`Desktop/sineos-launcher` abre el menú de aplicaciones Rofi con el tema `Desktop/sineos-rofi.rasi`; si Rofi no está disponible, usa XFCE Appfinder. El tema usa la paleta SDE, iconos y filtro difuso, sin indexar archivos. Puede invocarse como `/bin/sh /ruta/instalada/sineos-launcher`; XFCE debe apuntar Super+R a ese comando. `Desktop/applications/` aporta entradas para Configuración y Pantallas de XFCE, bloqueo de sesión, Documentos, Descargas y Espacio de trabajo. `sineos-open-folder` solo acepta destinos conocidos dentro de `$HOME`. El usuario instaló Rofi y las entradas, asignó Super+R y confirmó el inicio de Chrome y las demás entradas. El instalador reversible es `bash Scripts/Desktop/install-sineos-launcher-user.sh {status|install|uninstall}`.

`Desktop/sineos-picom-alpha-01.conf` es el perfil de Picom 12.5 para Debian 13: XRender, VSync, esquinas globales de 12 px, opacidad leve y halo azul difuso. XRender no añade desenfoque real. El usuario lo activó mediante el instalador persistente; no se recomienda copiarlo a mano porque el script también guarda XFWM y el fallback.

`Desktop/sineos-picom-trial.sh trial` ensaya el cambio de compositor por 45 segundos en una sesión X11. Desactiva temporalmente el compositor XFWM, inicia Picom con el perfil Alpha 0.1 y programa rollback automático. El comando imprime un token para ejecutar rollback antes del timeout. No configura autostart ni deja Picom permanente. La simulación aislada confirmó que rollback vuelve a activar XFWM.

`Desktop/sineos-picom-user.sh install` instala el perfil en configuración del usuario, registra el valor XFWM previo y crea un autostart de sesión. Si Picom no inicia, el helper restaura el valor XFWM anterior. `status` muestra el estado; `uninstall` detiene solo el PID registrado de Picom, quita sus archivos si coinciden con los hashes guardados y restaura el valor previo de XFWM. No pisa archivos preexistentes ni editados. El flujo install/uninstall y el fallback al fallar Picom pasaron ensayos aislados.

`Desktop/sineos-docklike-user.sh install` instala CSS en la ruta que Docklike reconoce (`~/.config/xfce4-docklike-plugin/gtk.css`). `transparent` actualiza el CSS gestionado y deja el panel inferior como una sola cápsula glass que cubre también los accesos fijos de XFCE. Los accesos y las ventanas abiertas conservan sus iconos; al pasar el cursor, el botón crece de 54 a 76 px, se eleva y recibe más brillo; el panel reserva 84 px para que el movimiento no se recorte. El icono mantiene el aumento ya aceptado, con un rebote breve. `top-glass` añade translucidez, brillo superior y respuesta hover solo al panel-1; conserva copia previa para `rollback-top-glass`. La configuración RGBA propia de cada panel no se modifica. `status` informa estos estados y `uninstall` retira el CSS gestionado, restaura el tamaño/fondo previos y limpia el respaldo de panel superior. Rechaza sobrescribir configuración existente o editada. Con Picom `xrender`, el estilo es translúcido, no añade desenfoque real del fondo.

`Desktop/applications-menu.css` se instala dentro de `~/.config/gtk-3.0/gtk.css` con `Desktop/sineos-appmenu-glass-user.sh {install|update|status|rollback}`. El bloque global da glass y brillo a los menús GTK, añade el estado activo al botón del reloj, viste el calendario y separa visualmente las miniaturas del Pager con estado cian activo. El instalador guarda el CSS previo y solo revierte si el archivo no cambió después.

`Desktop/sineos-window-glass-user.sh {install|status|rollback}` sincroniza el perfil Picom ya gestionado, valida su lectura, respalda la configuración anterior y reinicia Picom mediante el helper persistente con XFWM como fallback. El compositor aplica esquinas redondeadas y halo difuso a clientes X11 de cualquier toolkit; el CSS GTK no dibuja un segundo aro alrededor de las ventanas.

`Desktop/sineos-notify-theme-user.sh install` instala el tema GTK de notificaciones en `~/.themes/SineOS/xfce-notify-4.0/gtk.css` sin cambiar el daemon ni seleccionar el tema. El CSS fue aceptado por GTK 3; install/uninstall pasaron ensayo aislado. El usuario seleccionó **SineOS** en `xfce4-notifyd-config` y reportó que se ve bien; el tema anterior se conserva en el selector. `uninstall` elimina el archivo solo si su hash sigue intacto.

`Desktop/sineos-notify-position-user.sh bottom-left` respalda la ubicación actual de `xfce4-notifyd`, la mueve abajo-izquierda y envía una notificación de prueba si `notify-send` está disponible. `rollback` restaura exactamente la ubicación previa o elimina la propiedad si antes no existía. El usuario dejó activa abajo-izquierda. XFCE no expone un offset vertical; el tema GTK no puede mover el popup.

## Monitoring — check-open-webui.sh

### Propósito

Validar localmente la disponibilidad de Open WebUI.

### Dependencias

- `curl`;
- archivo local `~/.config/sineos/monitoring/open-webui.env`.

### Secretos

La URL Push permanece fuera de Git.

### Frecuencia

Recurrente mediante el mecanismo local de ejecución que se defina y documente.

### Deuda documental

Debe formalizarse el mecanismo exacto que programa su ejecución y el procedimiento para crear el monitor Push.

## Monitoring — check-postgresql.sh

### Propósito

Comprobar la disponibilidad real de PostgreSQL mediante `podman exec sineos-postgres pg_isready`.

### Dependencias

- Podman rootless;
- contenedor `sineos-postgres`;
- `pg_isready` dentro del contenedor;
- archivo local `~/.config/sineos/monitoring/postgresql.env`.

### Secretos

La URL Push permanece fuera de Git.

### Deuda documental

Debe formalizarse el mecanismo de ejecución recurrente y la creación/configuración del monitor correspondiente.

## NetworkPrivacy — install-network-privacy.sh

### Propósito

Integrar la aplicación SineOS Privacidad de red en el escritorio.

### Operaciones

```text
install
status
uninstall
```

### Qué realiza

- comprueba los archivos de la aplicación;
- valida Python 3;
- valida NetworkManager/`nmcli`;
- valida `dig` y `getent`;
- valida GTK3/PyGObject;
- prepara el directorio de estado;
- establece permisos;
- crea el archivo `.desktop`;
- actualiza la base de datos local de aplicaciones cuando está disponible.

### Limitación actual

Comprueba dependencias pero no instala automáticamente las que faltan.

### Documentación

- `Documentation/Operations/NetworkPrivacy.md`
- `Documentation/Architecture/Native-Applications.md`

## Security — sineos-secrets-audit.sh

### Propósito

Comprobar de forma recurrente la higiene de secretos de SineOS sin mostrar valores ni modificar configuración.

### Controles

- permisos de archivos `.env`;
- `.env` ignorados por Git;
- permisos de `~/.config/sineos`;
- nombres sensibles rastreados por Git;
- Gitleaks sobre snapshot versionado/versionable excluyendo archivos ignorados;
- Gitleaks sobre historial Git;
- estado del working tree.

### Reportes

Se guardan fuera del repositorio bajo `~/.local/state/sineos/security/` con permisos privados.

### Estado

Validado el 23-09-2026: 12 controles OK, 0 advertencias, 0 errores; snapshot versionable e historial Git sin hallazgos.

## Automatización fuera de Scripts/

No toda automatización debe vivir literalmente bajo `Scripts/`.

Por ejemplo, `Containers/stacks/postgres/Makefile` es una interfaz operativa del stack PostgreSQL y ofrece comandos para validar configuración, descargar imagen, iniciar, detener, reiniciar, consultar estado, logs y health.

Se conserva junto al stack porque su contexto natural es PostgreSQL.

## Scripts de una sola vez

Los scripts usados durante construcción, reparación o migraciones anteriores no deben copiarse al repositorio sin revisión.

Si se recuperan desde el equipo local, historial de shell, backups u otras fuentes, cada uno debe clasificarse.

Resultado posible:

```text
seguir usando        -> Scripts/<función>/
migración relevante  -> Scripts/Migrations/
reemplazado          -> no reincorporar
diagnóstico útil     -> integrar y documentar
experimental         -> no presentar como estable
contiene secretos    -> sanear antes de considerar publicación
```

Los directorios nuevos solo se crean cuando exista un archivo real que los justifique.

## Próximas acciones

- crear documentación específica del auditor;
- crear documentación específica del sistema de monitoreo;
- eliminar rutas locales rígidas del auditor;
- formalizar cómo se programan los checks de monitoreo;
- inventariar scripts históricos existentes en el equipo y decidir cuáles merecen incorporarse;
- incorporar futuros scripts de backup y recovery cuando sean implementados y validados.
