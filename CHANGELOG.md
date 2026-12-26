# Changelog
- Retirado Uptime Kuma del host y de SineOS: eliminadas imagen, datos, timers y validación de restore; las comprobaciones de Open WebUI/PostgreSQL ahora son locales y manuales.
- Recuperado el volumen externo InfoDGRC tras una desconexión USB durante TD-021: reparación mediante Windows Recovery en QEMU/KVM, montaje NTFS normal restaurado y repositorio Restic revalidado sin errores.
- Cerrado TD-003: backup lógico PostgreSQL validado mediante SHA-256 y restauración real en una instancia PostgreSQL 18 temporal aislada; roles y estructura verificados, entorno temporal eliminado y producción intacta.
- Inicializado y validado el repositorio Restic cifrado de TD-021 en `SineOsBackups`: formato v2, cero snapshots y `restic check` sin errores; el backup permanece deshabilitado hasta crear y restaurar el primer snapshot.
- Instalado y validado Restic 0.18.0 desde Debian 13 para TD-021; el repositorio externo permanece sin inicializar y el backup sigue deshabilitado.
- Preparado y validado el destino físico de TD-021 en `/media/argenis/InfoDGRC/SineOsBackups`: disco externo distinto de `/dev/sda`, UUID comprobado, 333G libres y prueba de escritura correcta; backup todavía deshabilitado.
- Cerrado TD-022: `SineOS · Mantenimiento` validó persistencia, rollback, GUI/timer y acceso GitHub no interactivo mediante el socket GCR aun con el agente SSH normal inutilizable.
- Corregido el protocolo documental de backup para evitar autorreferencia del COMMIT B; el hash de sincronización queda en estado local y la evidencia remota es `HEAD local = origin/main = main remoto`.
- Aclarado el RPO: el corte externo certificado actual es trimestral y puede implicar hasta 3 meses de pérdida si no existen copias intermedias; 24 h/7 días quedan como objetivos aspiracionales, no garantías actuales.
- Validado el rollback de `SineOS · Mantenimiento`: desinstalación limpia, conservación de estado/configuración, reinstalación con ciclo trimestral persistente, timer `enabled/active`, permisos 700/600 y Git limpio.
- Validada la GUI y el lanzador XFCE de `SineOS · Mantenimiento`: estado trimestral correcto, botones de adopción/sincronización protegidos, backup bloqueado por TD-021 y Git limpio al cerrar.
- Añadida protección en `SineOS · Mantenimiento` para impedir registrar/sincronizar dos veces la misma auditoría trimestral.
- Adoptada la auditoría trimestral del 24-09-2026 en `SineOS · Mantenimiento`: próxima revisión 24-12-2026, estado 700/600, timer activo y servicio de recordatorio en `success` con ciclo vigente.
- Validada la instalación local de `SineOS · Mantenimiento`: wrapper local, timer `enabled/active`, estado/configuración privados y Git limpio; adopción inicial todavía pendiente.
- Corregida la instalación de `SineOS · Mantenimiento` para no cambiar permisos de archivos versionados; ahora usa un wrapper local en `~/.local/bin` y lanza la auditoría mediante `bash`.

Todos los cambios relevantes de SineOS se documentan en este archivo.

## [Unreleased]

### Escritorio XFCE — 2026-12-25

- Retirado el aro azul de las ventanas por decisión del usuario. Picom vuelve a usar sombras neutras; el perfil persistente refleja el ajuste.
- Registrados los scripts y ajustes de SDE Alpha 0.1 y el estado del acceso local a la carpeta compartida con Windows. La aceptación visual pendiente se mantiene en el informe de avance.


### Ajuste local del kernel, Podman y Windows — 2026-12-19

- Documentada la actualización del invitado Windows para el trabajo académico: 8 GiB, 4 CPU, renderizado Helios por Intel Iris Xe y arranque verificado; Solid Edge y Teams simultáneos quedan pendientes de prueba y el piloto sigue sin certificación.
- Registrados el kernel Debian 7.3.4 con 6.12.122 conservado como respaldo, la limpieza de kernels antiguos y la retirada de entradas UEFI obsoletas; tras reiniciar, Debian inició sin el aviso EFI.
- El respaldo validado del 18-12-2026 ya está registrado en [Backup-Status.md](Documentation/Recovery/Backup-Status.md): `SineOsBackups-181226-2303`, snapshot `a0feef40`. No se declara que esa copia incluya los cambios posteriores del 19-12.
- Evidencia y límites: [actualización operativa local del 19-12](Documentation/Operations/SineOS-Office-Workstation-Update-2026-12-18.md). No se versionaron Compose local, credenciales, imágenes ni datos privados.


### Actualización del entorno local SineOS Office y Podman — 2026-12-18

- Registrado el uso actual de Windows mediante un único escritorio remoto completo; se retiraron los lanzadores individuales de Word, Excel y PowerPoint de Debian y se conservaron los accesos de LibreOffice y ONLYOFFICE.
- Retirada la aplicación web de Google Meet instalada en Chromium; Chromium permanece.
- Retirados de Podman tres contenedores Windows de recuperación detenidos; se conservaron sus carpetas de discos de recuperación. La captura actual muestra un solo contenedor Windows, `sineos-office-windows`, detenido al momento de la consulta.
- La configuración local del invitado Windows usa 4 GiB y 2 CPU; el límite de CPU de Podman también queda en 2 vCPU.
- Añadido al lanzador local FreeRDP el reenvío de audio de salida, micrófono y cámara. La detección del hardware en Debian fue observada; comprobar estos dispositivos dentro de Windows después de reconectar sigue **PENDING**.
- En la captura `podman ps -a`, Uptime Kuma no estaba presente y los contenedores de PostgreSQL, Open WebUI y Stirling PDF estaban detenidos. Se conserva su definición Compose para Uptime Kuma, pero README deja de presentarlo como servicio desplegado.
- [Registro operativo del 18-12-2026](Documentation/Operations/SineOS-Office-Workstation-Update-2026-12-18.md). La limpieza de aplicaciones Windows fue realizada por el usuario; la selección exacta y sus efectos no se midieron. El Bluetooth de la laptop no se ha pasado a Windows.
- Este cambio es documental y **no certifica ni descongela** el piloto SineOS Office.

### Seguridad #2 / TD-010 — NNP de Ollama — 2026-10-22

- Aplicado manualmente `NoNewPrivileges=yes` al servicio systemd del sistema `ollama.service`, cuenta `ollama:ollama`, mediante `90-sineos-nnp.conf` (`root:root`, `0644`).
- Validación de unidad, recarga y reinicio con RC=0; servicio activo y NNP verificado en el proceso principal PID 49947 y el auxiliar `llama-server` PID 50133.
- Inferencia con `qwen2.5-coder:3b-instruct` satisfactoria antes y después: HTTP 200, respuesta `4`, `done=true`; duraciones 9.92 s y 4.48 s sin atribuir mejora a NNP.
- Actualizada la documentación a auditoría operativa parcial de AppArmor. Ollama sigue sin confinamiento AppArmor y sin seccomp activo según evidencia previa; persiste `apparmorEnabled=false` en Podman 5.4.2 rootless.
- Reversión ensayada, regresiones ampliadas, perfil AppArmor de Ollama y controles compensatorios de contenedores: **PENDING**. TD-010 y Seguridad #2 abiertos; Office permanece congelado.
- Registro basado en evidencia operativa del usuario; esta actualización local es documental y no ejecuta cambios del sistema.

### Piloto local SineOS Office: corte y pendientes — 2026-10-17

- Documentado el piloto funcional sobre Debian 13 XFCE/X11: Windows 11 Pro en Dockur/QEMU-KVM + Podman rootless; Microsoft Office LTSC Professional Plus 2024; FreeRDP actualizado de 3.15.0 a 3.32.1 desde Trixie Backports.
- Confirmados lanzadores XFCE sin terminal ni contraseña interactiva para Word/Excel/PowerPoint mediante RAIL, y acceso al escritorio Windows. DOCX desde Thunar y lectura/edición/guardado en carpeta Samba dedicada probados.
- Registradas **limitaciones reales**: RAIL residual tras cerrar apps, conexiones que bloquean el acceso al escritorio, falsos avisos de `files-*.log`, latencia y pruebas parciales de XLSX/PPTX, permisos amplios de `shared` y gestión concurrente pendiente.
- Identificada la tarea WinApps `TimeSync` con PowerShell en ejecución; deshabilitada reversiblemente en Windows. Persisten sesiones RAIL auxiliares; no se declara resuelta la causa completa.
- **Riesgo abierto: sin backup/restore validado de la VM**. Estado de licenciamiento no auditado, pruebas de fidelidad académica/rendimiento/seguridad pendientes; no se publicó imagen, configuración secreta ni scripts locales sin revisar.
- Publicado el [registro operativo y punto de reanudación](Documentation/Operations/SineOS-Office-Pilot-2026-10-17.md); actualizado seguimiento [#7](https://github.com/ArgenisPadill/SineOS/issues/7). **Documentación de piloto, no certificación ni implementación oficial SLDE/SDE; prioridades originales intactas.**

### Estudio de compatibilidad Word/Excel (SLDE-11) — 2026-10-16

- Registrado [issue #7](https://github.com/ArgenisPadill/SineOS/issues/7) por incompatibilidad de plantillas universitarias en LibreOffice/ONLYOFFICE y acceso limitado desde herramientas web.
- Creado [Office-Compatibility-Planning.md](Documentation/Architecture/Office-Compatibility-Planning.md) con alternativas, diagnóstico reproducible, evaluación de KVM/libvirt/WinApps, licenciamiento, privacidad, rendimiento, recuperación y criterios de aprobación.
- Enlazado el estudio desde el README, índice, roadmap y SLDE módulo 11 **sin modificar los 16 módulos, SDE congelado, seguridad ni la precedencia A → B → C → D → E → F**.
- Cambio **únicamente documental**: sin ejecutar comandos en la laptop, instalar software, crear VM, alterar datos/servicios, certificar una solución ni abrir una nueva prioridad.

### Política de evolución tecnológica controlada — 2026-10-11

- Adoptada y documentada la directriz de preservar filosofía, estabilidad, compatibilidad, seguridad, bajo consumo, reproducibilidad y recuperación ante avances tecnológicos futuros.
- Creado `Documentation/Architecture/Technology-Evolution-Policy.md` con reglas de evaluación, selección, pruebas, licencias, contratos e interfaces cuando se justifiquen, compatibilidad, rollback y aceptación explícita.
- Registrados como **candidatos de estudio, no dependencias**: Rust, Mojo, Zig, Gleam, Odin, MoonBit, Hare, Carbon y Koka; otras tecnologías futuras podrán evaluarse bajo los mismos criterios.
- La ejecución técnica se difiere hasta concluir compromisos vigentes y consolidar una base estable. **Se preservan sin cambio los gates y la precedencia Seguridad → SDE → Oracle/n8n/Minecraft → reproducibilidad → SLDE y el resto de tareas.**
- Actualizados README, índice documental, roadmap y planeación SLDE. Cambio solo documental: sin instalaciones, migraciones, servicios nuevos, deuda cerrada ni modificaciones del sistema anfitrión.


### Oracle Cloud, n8n y Minecraft: nueva prioridad post-SDE — 2026-10-09

- Aprobado el orden **Seguridad → SDE 1.0 → Oracle Cloud/n8n/Minecraft → resto del backlog**, sin cerrar ni cancelar deuda y proyectos existentes.
- Creado [issue #5](https://github.com/ArgenisPadill/SineOS/issues/5) y `Documentation/Architecture/Oracle-Cloud-n8n-Minecraft-Planning.md` para planear **n8n local en SineOS**, **n8n externo en Oracle Always Free** y **Minecraft Java opcional** aislado.
- Documentado objetivo de disponibilidad 24/7 independiente de la laptop, sujeto a capacidad OCI, seguridad, licencia/costos, controles, backups y pruebas; no se promete SLA ni cero gasto de terceros.
- Registrado que **n8n Community es gratis para autohospedaje permitido pero fair-code, no open source OSI**; quedará sujeto a validación de licencia.
- Actualizados roadmap maestro, issue #4, estado global e índice documental. **Sólo documentación:** sin acceder a OCI, borrar VM, cambiar reglas ni desplegar servicios.


### Documentación académica Obsidian/Templater — 2026-10-09

- Auditado el inventario original de siete plantillas académicas funcionalmente validadas el 19-09-2026, preservándolas sin alteraciones.
- Documentadas las extensiones `Evaluacion.md` (`EVA`, examen o exposición) y `Plan de clase.md` (`PLC`, planeación de la Universidad de Xalapa) en `Documentation/Operations/Academic-Templates-Extensions.md`.
- Formalizado el flujo **Ctrl + N → Ctrl + P → comando individual** mediante **Templater / Template Hotkeys**, con rutas reales del Vault y distinción frente al complemento nativo Templates.
- Registrados contratos MAT/UNI/EVA/PLC, seguridad, prevención de duplicados, formatos YAML, rúbricas de ejemplo, fechas, límites y campos docentes pendientes.
- Advertida la incompatibilidad bidireccional entre `Examen.md` antiguo y `Evaluacion.md` nuevo; no se modificó el código de las plantillas históricas.
- Alineados README principal, índice documental, modelo del Knowledge Vault y documento histórico académico.
- Comprobada sintaxis de las dos versiones entregadas; Plan de clase superó pruebas simuladas de las tres modalidades y bloqueos básicos. **La ejecución real en Obsidian, los comandos locales y el contenido actual del Vault no fueron verificados remotamente**.
- Cambios **exclusivamente documentales** en el repositorio. Sin modificar runtime, secretos, Vault, deuda técnica ni los gates de Seguridad → SDE.


### Preservación de acuerdos anteriores — 2026-10-08

- Aclarado que la ampliación SLDE es aditiva y no modifica ni sustituye la planificación congelada de SDE, el gate de seguridad, la deuda técnica ni los pendientes previos a esta conversación.
- Las dudas de viabilidad y la selección de tecnologías y alternativas se resolverán en el momento de su implementación, con criterios técnicos y evidencia. Ninguna herramienta de la lista queda aprobada automáticamente.
- El orden obligatorio es Seguridad → SDE; el trabajo posterior es una propuesta organizativa revisable, sin reordenar automáticamente los compromisos existentes.
- Cambios exclusivamente documentales, sin instalaciones ni alteraciones del host.

### Priorización maestra y SLDE — 2026-10-08

- Fijado el orden obligatorio: **seguridad pendiente → implementación/certificación SDE 1.0 → reproducibilidad y expansión modular**.
- Creado `Documentation/Operations/Project-Roadmap.md`, con fases, gates, deuda operativa no olvidada y fuentes de verdad.
- Registrada la propuesta SLDE de 16 módulos opcionales en `Documentation/Architecture/SLDE-Planning.md`, sin instalaciones ni cambios de runtime.
- Incorporados issues #2 (seguridad), #3 (SLDE) y #4 (roadmap maestro); preservado issue #1 (SDE).
- Sin alterar la clasificación/cierre de las 15 TD vigentes ni declarar SDE o SLDE implementados.
- Alineado el alcance de certificación de SDE a los criterios C0–C12 de su Definition of Done.
- Cambios únicamente documentales en GitHub; no se ejecutaron pruebas físicas nuevas.


### Auditoría integral del repositorio — 2026-10-07

- Ejecutada revisión transversal de README, Lifecycle, Operations, Recovery, Security, Apps, Scripts, stacks y SDE.
- Corregido un error sintáctico real en `Apps/Maintenance/backup_engine.py` causado por comillas anidadas dentro de f-strings.
- Sincronizados estados de TD-001/003/004/005/016/020/021/022/023 como cerrados en documentos que todavía los trataban como pendientes.
- Actualizados Lifecycle 06, 08, 09, 11, 13 y 15 para reflejar el estado vigente.
- Sincronizados `Health-Status.md` y `Backup-Status.md` con el snapshot validado más reciente documentado.
- Corregido `Security-Baseline.md`: secretos, Open WebUI, deny-by-default, DR e inventario documental de puertos.
- Registrado TD-025 para eliminar rutas rígidas de `sineos-audit.sh`.
- Actualizado Open WebUI para reflejar secret persistente y backup/restore ya validados.
- Separado explícitamente estado actual e historial cronológico en documentación de recovery/mantenimiento.
- Creado `Documentation/Operations/Repository-Audit-2026-10-07.md` como evidencia de la revisión.
- No se modificó runtime de seguridad ni SDE en la laptop; esos cambios permanecen sujetos a validación física.


### SineOS Desktop Experience (SDE) — 2026-10-07

- Congelada y consolidada la planeación funcional de SDE 1.0 sobre Debian 13 + XFCE 4.20 + X11 + LightDM.
- Documentados UX, sesión/energía, integración de red/dispositivos, impresión/escaneo, privacidad/acceso remoto, salud de hardware, actualizaciones/migración, roadmap y Definition of Done.
- Definida Alpha 0.1 como etapa de seguridad operacional antes de cambios visuales.
- Congelados backup pre-SDE, SHA-256, `manifest.json`, `checksums.sha256`, restore dry-run, restore reanudable y Last Known Good.
- Congelado `ownership.json` con tipos `owned`, `managed-block` y `observed`, preservación de cambios manuales y uninstall seguro.
- Congelada Configuración avanzada con niveles de riesgo, checkpoints ligeros de 7 días, rollback automático ante falla crítica y recomendación de reversión ante inestabilidad.
- Corregida la política de batería para actualizaciones: <=50 % requiere corriente y superar 50 %, salvo batería degradada que no pueda alcanzar ese nivel.
- Completada la política de respaldo urgente ante fallas de RAM/CPU/GPU y la bitácora exacta de acceso remoto.
- Actualizado el issue maestro #1 para eliminar criterios obsoletos y reflejar el estado real.
- La implementación física sobre la laptop queda pausada hasta concluir la etapa de seguridad pendiente de SineOS.


### Red, privacidad y seguridad — 2026-09-23

- Activado y validado nftables con política de entrada restrictiva y excepción de LocalSend limitada a la LAN configurada.
- Eliminados KDE Connect, i2pd y redsocks tras verificar que no eran necesarios para la operación actual.
- Reparado el servicio de split tunneling de Proton VPN instalando los headers del kernel y el metapaquete `linux-headers-amd64`.
- Validado el ciclo Proton VPN: interfaz WireGuard, policy routing y DNS de Proton durante la conexión.
- Integrado DNSCrypt en el perfil Wi-Fi de confianza sin imponerlo globalmente a redes nuevas o cautivas.
- Añadida NetworkPrivacy v0.3, aplicación GTK3 para administrar DNSCrypt por perfil, detectar Proton VPN y restaurar la configuración DNS original.
- Añadido instalador de NetworkPrivacy y lanzador para la categoría Internet de XFCE.
- PostgreSQL limitado a `127.0.0.1:5432` y ajustado a política de arranque manual.
- Conservados AnyDesk, Dropbox, MEGA y Avahi por uso funcional; permanecen sujetos a la política del firewall.
- Tor queda pendiente de determinar si alguna aplicación lo utiliza antes de retirarlo o conservarlo.
- Definida como etapa final de seguridad una validación defensiva asistida por agente basada en `mukul975/Anthropic-Cybersecurity-Skills`, con commit revisado, allowlist explícita y primera pasada de solo lectura.
- La biblioteca externa no se activa completa por defecto: SineOS separa los procedimientos defensivos de las técnicas ofensivas/dual-use y mantiene revisión humana antes de cualquier remediación.
- Auditado Stirling PDF 2.14.3: se confirmó que el entrypoint upstream restablece `/configs` a permisos 755 en cada arranque; el hallazgo queda documentado y pendiente de reevaluar en una futura versión estable sin introducir un parche local frágil.
- Adoptada la política formal de gestión de secretos de SineOS, incluyendo ubicaciones permitidas, permisos, inventario, escaneo con Gitleaks y criterios de rotación.
- Ejecutado Gitleaks 8.16.0 sobre el working tree y todo el historial Git: 0 hallazgos en ambos escaneos; reportes locales almacenados fuera del repositorio con permisos restrictivos.
- Validado `WEBUI_SECRET_KEY` persistente de Open WebUI mediante dos recreaciones completas del contenedor conservando el mismo secret, volumen persistente e imagen; TD-005 cerrado.
- Validado `sineos-secrets-audit.sh` v1.1.0 con 12 controles OK, 0 advertencias y 0 errores; documentados los procedimientos de rotación y cerrado TD-001.
- Adoptada la política general de backups: Restic como motor preferente de backup cifrado/versionado, Btrfs/Snapper reservado para rollback local, con frecuencia, retención, verificación y restore definidos; TD-002 cerrado.
- Ampliada la política de mantenimiento: auditoría profunda cada 3 meses, respaldo oficial en disco externo bajo `SineOsBackups`, validación mediante `restic check` + restore de prueba, GitHub como respaldo de configuración y bitácora `Respaldo-<commit>.md` con gate de sincronización.
- Añadido `sineos-health-audit.sh` para la primera validación del estado trimestral de SineOS; aplicación nativa y servicio/timer permanecen pendientes hasta validar el auditor real.
- Primera auditoría profunda ejecutada: 14 OK, 7 advertencias y 2 errores de certificación; se refinó el auditor a v1.1.0 para incluir `/usr/sbin` y distinguir paquetes locales de repositorios huérfanos.
- Segunda auditoría profunda: 20 OK, 5 advertencias y 0 errores tras instalar `debsecan` y aplicar la actualización de seguridad pendiente; auditor refinado a v1.2.0 para eliminar falsos positivos sin ocultar fallos reales.
- Validado definitivamente `sineos-health-audit.sh` v1.2.3: 21 OK, 0 advertencias, 0 errores y `RESULTADO: OK`; TD-020 cerrado.
- Añadida la primera implementación de `SineOS · Mantenimiento`: GUI GTK3, estado local privado, gate Git/GitHub, lanzador interactivo del auditor y timer de usuario; TD-022 permanece abierto hasta validación local.
- El bloque de backup de la aplicación permanece deshabilitado hasta implementar y validar TD-021; no se ejecuta Restic ni se escribe en discos externos desde esta versión.

### Automatización y organización

- La automatización visual de XFCE se trasladó a `Scripts/Desktop/`.
- La documentación visual se trasladó a `Documentation/Operations/XFCE-Visual-Configuration.md`.
- La aplicación NetworkPrivacy permanece en `Apps/NetworkPrivacy/`; su instalación e integración de escritorio se automatiza desde `Scripts/NetworkPrivacy/`.


### Documentación

- Creada `Documentation/Lifecycle/` como guía viva y numerada de construcción/reconstrucción de SineOS, desde preparación de Debian hasta el estado actual.
- Añadidos comandos operativos listos para terminal y estados `VALIDADO`, `VALIDADO HISTÓRICAMENTE` y `PENDIENTE DE REVALIDAR` para evitar documentar como hecho lo que aún no se ha reproducido desde cero.
- Creado `Apps/README.md` como catálogo de programas propios de SineOS; NetworkPrivacy queda registrada como primera aplicación de referencia.
- Integrados en la guía los ciclos de Debian, XFCE, Git/SSH, Podman, PostgreSQL, Ollama, Open WebUI, Knowledge Vault/Miyo, monitoreo, seguridad, NetworkPrivacy, automatización y auditoría.
- Identificados como huecos de reproducibilidad los timers de monitoreo y el ruleset nftables, que funcionan en el equipo pero todavía no están versionados como código.

- Creado un índice central de documentación en `Documentation/README.md`.
- Adoptado un estándar documental con Definition of Done por componente.
- Adoptado un estándar de ciclo de vida para scripts y automatizaciones.
- Creado `Scripts/README.md` como catálogo operativo de los scripts versionados.
- Clasificados scripts pilares, recurrentes, de instalación, migración, one-shot y experimentales.
- Registrados explícitamente los huecos documentales que deben cerrarse con procedimientos validados.

- Adoptado y documentado el estándar de aplicaciones nativas de SineOS a partir de la experiencia de NetworkPrivacy.
- Definido Python 3 + GTK3/PyGObject como patrón preferente para utilidades pequeñas de escritorio cuando una GUI aporta una mejora operativa real.
- Establecidos como entregables mínimos: código fuente, instalador reproducible, integración con el menú, dependencias, manual de instalación, documentación operativa, justificación y validación funcional.
- Congelado el estándar de experiencia de usuario para aplicaciones SineOS: uso cotidiano sin terminal, estado visible, acciones contextuales, lenguaje humano, divulgación progresiva, prevención de errores, safe defaults, feedback verificable, rollback, consistencia e integración natural con XFCE.

- Creado el `README.md` principal de SineOS.
- Documentada la arquitectura general del proyecto.
- Documentada la separación entre el repositorio operativo y el Knowledge Vault.
- Documentada la arquitectura híbrida de inteligencia artificial.
- Documentado el sistema académico basado en Obsidian y Templater.
- Documentadas las relaciones MAT, UNI, TAR, ACT, EXA, PRO y ETA.
- Documentadas las reglas de evaluación para Exámenes y Proyecto Integrador.
- Registrada la batería de pruebas funcionales de los siete templates académicos.

### Knowledge Vault

- Definida la arquitectura semántica principal del Vault.
- Establecida Obsidian como fuente permanente de verdad.
- Integrado Miyo como índice y motor de búsqueda semántica.
- Validada la consulta semántica mediante Miyo CLI.
- Validada la integración agentic entre modelos cloud y el Vault.
- Definida la convención de fechas `DD-MM-AAAA`.
- Adoptados identificadores estables para las entidades académicas.
- Establecido el principio de una única nota vigente para evitar recuperación semántica de versiones obsoletas.

### Inteligencia artificial

- Establecida la estrategia:

  `Local first → free cloud when useful → paid DeepSeek only when it adds value.`

- Ollama/Qwen definido para tareas locales, privadas y offline.
- Gemini 3.8 Flash definido como backend cloud principal.
- DeepSeek integrado y validado para razonamiento y programación.
- Groq probado y retirado de la arquitectura operativa debido a problemas observados durante la integración con Copilot/OpenCode.
- Codex reservado como agente especializado de programación.
- NotebookLM reservado como herramienta independiente de investigación y docencia.

### Sistema académico

Se validaron funcionalmente:

- `Materia.md`
- `Unidad.md`
- `Tarea.md`
- `Actividad.md`
- `Examen.md`
- `Proyecto-Integrador.md`
- `Etapa-Proyecto.md`

Se validaron:

- creación dinámica del árbol académico;
- relaciones padre-hijo mediante IDs estables;
- protección de notas estructurales;
- detección de duplicados;
- selección de Unidades;
- reglas de Exámenes según modalidad;
- creación de Proyecto Integrador;
- numeración automática de Etapas;
- relación única PRO + UNI → ETA;
- cálculo acumulativo del valor de las Etapas;
- rechazo de valores superiores al disponible;
- bloqueo de nuevas Etapas al alcanzar el valor total del Proyecto.

### Correcciones

Corregido `Etapa-Proyecto.md` para utilizar el contrato real de `Unidad.md`:

```text
fmUnidad.numero        → fmUnidad.unidad
fmUnidadActual.numero  → fmUnidadActual.unidad
```

La corrección fue posteriormente validada mediante pruebas funcionales.

SHA-256 de la versión validada:

```text
75bfeb327fdc5ee04a54f55eb0fb66de409b6559794399ade51bebb8ac5a5218
```

### Infraestructura en progreso

- Open WebUI configurado para acceso local.
- Integración Open WebUI → Ollama establecida.
- Añadida exclusión de reportes locales de auditoría en `.gitignore`.
- Desarrollada una nueva versión del auditor de SineOS para diagnóstico ampliado.

### Pendiente actual

- Fijar versión/digest de Open WebUI y retirar `restart: unless-stopped` de forma controlada.
- Determinar consumidores de Tor.
- Validar Ollama desde otro equipo y revisar nftables frente a Podman/netavark.
- Auditar AppArmor.
- Implementar backups, snapshots y recuperación ante desastre.
- Definir actualización del CLI de Miyo y crear templates técnicos.

---

## [2026-09-19]

### Academic Knowledge System

Cierre funcional de la primera versión completa del sistema académico de SineOS.

Estado:

```text
Materia               OK
Unidad                OK
Tarea                 OK
Actividad              OK
Examen                 OK
Proyecto Integrador    OK
Etapa Proyecto         OK
```
