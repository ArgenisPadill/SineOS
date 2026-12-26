# SineOS — Roadmap maestro de pendientes

**Fecha de decisión:** 08-10-2026; **actualización explícita de prioridades:** 09-10-2026
**Estado:** vigente para priorización y seguimiento; las excepciones de alcance se registran explícitamente.
**Seguimiento maestro:** [GitHub issue #4](https://github.com/ArgenisPadill/SineOS/issues/4)

## Regla transversal de ejecución (22-10-2026)

Se adopta para **todo SineOS** el [Lineamiento general de ingeniería y entregas verificables](../Architecture/Engineering-Delivery-Standard.md): **cada avance aporta valor, se valida con pruebas reales pertinentes y cuenta con reversión/recuperación proporcional al riesgo antes de continuar**. Implementar incrementalmente permite aceptar funciones parciales sin falsificar certificaciones de proyecto. Aplica a Seguridad, SDE, Oracle/n8n, reproducibilidad, SLDE, Core, aplicaciones y módulos; la asistencia de Codex no sustituye pruebas ni autorización.

Esta norma define **el método**, no un nuevo proyecto, fase, permiso de intervención ni cambio de prioridades. Todas las fases A → F y sus gates conservan precedencia.

## Regla de precedencia aprobada

## Herramientas transversales pendientes — Codex multiagente (22-10-2026)

[Plan de orquestación multiagente](../AI/Multiagent-Codex-Planning.md) · [issue #11](https://github.com/ArgenisPadill/SineOS/issues/11): propuesto **1 coordinador + hasta 3 subagentes** para tareas independientes de Seguridad, Arquitectura y QA, comenzando por un piloto de análisis en solo lectura con sandbox técnico y aceptación explícita. **NO IMPLEMENTADO / NO PROBADO / NO AUTORIZA EJECUCIÓN.** Es un método transversal futuro, no una nueva fase de proyecto ni un cambio de la precedencia A → B → C → D → E → F; no descongela Office ni sustituye controles previos.

1. **Seguridad:** terminar hardening pendiente y obtener evidencia real de los controles críticos.
2. **SineOS Desktop Experience (SDE):** ejecutar el diseño ya consolidado, certificarlo y recuperar si falla.
3. **Oracle Cloud + automatizaciones:** plan híbrido n8n local/externo y Minecraft opcional, sujeto a capacidad, costo cero, seguridad y recuperación; implementación **después de certificar SDE**.
4. **Resto de pendientes:** reproducibilidad → gestor modular SLDE → módulos ligeros → laboratorios aislados → cargas pesadas.

**A → B → C es el orden expresamente solicitado el 09-10-2026.** Las fases D en adelante conservan alcance, evidencia, riesgos y dependencias propias; ninguna deuda crítica para seguridad/SDE se aplaza por esta repriorización. No hay fechas comprometidas ni instalaciones autorizadas por este documento.

## Actualización de prioridad aprobada (09-10-2026)

- Nueva **fase C (Prioridad 3)**: [Oracle Cloud, n8n local/externo y Minecraft](../Architecture/Oracle-Cloud-n8n-Minecraft-Planning.md), [issue #5](https://github.com/ArgenisPadill/SineOS/issues/5).
- **La implementación no ha comenzado:** no se verificó consola OCI ni si existe VM; no se borró, instaló ni modificó infraestructura.
- Las fases antes C/D/E pasan ahora a **D/E/F** respectivamente; sus tareas y estados **no cambian**. La nueva precedencia es una decisión explícita posterior y se impone solamente para ordenar la ejecución futura, sin saltarse gates críticos anteriores.

## Regla de continuidad y preservación de acuerdos anteriores (08-10-2026)

**Todo lo que estaba planeado, documentado, congelado, aprobado, implementado o pendiente antes de la conversación del 08-10-2026 se mantiene tal como estaba.** Esta ampliación del roadmap es **aditiva**, no sustituye documentos anteriores, no altera el alcance técnico congelado de SDE, no modifica los 15 registros TD existentes ni cambia sus criterios de cierre, evidencia, dependencias o estado. Las certificaciones y decisiones técnicas anteriores siguen siendo válidas en el alcance en que fueron documentadas.

- El 08-10 se aprobó **Seguridad → SDE** y el 09-10 se añadió expresamente **Oracle/n8n/Minecraft como prioridad inmediata posterior a SDE**. Los gates y requisitos de Seguridad y SDE se conservan.
- Los proyectos y pendientes preexistentes **no se cancelan, eliminan, reinician, reemplazan, degradan ni se consideran concluidos** por incluirlos en este roadmap. Sus especificaciones y fuentes originales conservan autoridad.
- A partir del 09-10, **Oracle/n8n/Minecraft precede al resto posterior a SDE**; el orden de las iniciativas **después de Oracle** continúa como sugerencia organizativa, sin desplazar dependencias de seguridad/recuperación ni cambiar compromisos de cada tarea.
- El catálogo SLDE y los métodos de integración son **candidatos por estudiar**, no un listado obligatorio de instalaciones, soluciones escogidas ni compromisos de compatibilidad.
- Ante una duda futura se evaluará la necesidad real, factibilidad, ventajas, restricciones, seguridad, rendimiento, mantenimiento, costos/licencias, compatibilidad con SineOS y opciones equivalentes o mejores. El resultado posible incluye **adoptar, sustituir, adaptar, ejecutar remoto, posponer o descartar**, documentando el motivo y la alternativa.
- **No se modifica una decisión congelada ni se cierra un pendiente anterior por inferencia.** Si surge una propuesta que lo contradice, se documenta aparte y se solicita una decisión explícita antes de tocar la especificación original.
- La evaluación futura tampoco autoriza instalaciones o cambios de configuración por sí sola: se mantiene la regla de pruebas, backup, rollback y validación.

**Principio:** continuidad primero; las nuevas ideas amplían el inventario sin borrar historia, compromisos anteriores ni tareas abiertas.

## Situación al aprobar el roadmap

- Base Debian 13/XFCE, Podman rootless, apps nativas y servicios principales: funcionales según evidencia versionada.
- Backup, restore y DR: cuentan con pruebas certificadas anteriores. No equivale a verificar su estado físico actual.
- Seguridad: controles importantes cerrados; hardening restante en curso.
- SDE 1.0: planeación funcional y preparación técnica Alpha 0.1 consolidadas; implementación física **sin iniciar**.
- SLDE y sus 16 módulos: iniciativa nueva **planificada**, ningún componente nuevo instalado por este cambio.

## Directriz transversal — Evolución tecnológica controlada (11-10-2026)

Se adopta la [política de evolución tecnológica](../Architecture/Technology-Evolution-Policy.md) como criterio permanente para **evaluar** posibles cambios de lenguajes, herramientas, runtimes, motores, interfaces o estándares. **No es una fase nueva ni un permiso de implementación.** Su ejecución técnica queda diferida hasta cerrar los compromisos actuales y consolidar un baseline funcional, reproducible y recuperable, con aprobación expresa de cada incorporación.

- Preserva sin cambios las fases A → B → C → D → E → F, sus gates y las decisiones congeladas de Seguridad/SDE, así como los compromisos anteriores.
- No crea deuda TD, no modifica el estado de los 15 TD vigentes, no reemplaza aplicaciones funcionales y no exige instalar lenguajes.
- Rust, Mojo, Zig, Gleam, Odin, MoonBit, Hare, Carbon y Koka son candidatos de observación, **no una lista de adopción**.
- Cualquier propuesta deberá acreditar necesidad, alternativas, compatibilidad, licencias, seguridad, impacto en recursos, pruebas, documentación, mantenimiento y rollback.
- La investigación documental no autoriza pilotos sobre el host ni altera las prioridades. El desarrollo opcional de toolchains se relacionará con SLDE cuando corresponda y sea autorizado.

## A · PRIORIDAD 1 — Seguridad (EN CURSO)

**Issue:** [#2 — Gate de seguridad](https://github.com/ArgenisPadill/SineOS/issues/2).
**Fuente de verdad:** [Security-Baseline](../Security/Security-Baseline.md), [Technical-Debt](Technical-Debt.md) y [estado global](../Lifecycle/15-Estado-actual.md).

- [ ] TD-010: auditar AppArmor con perfiles aplicados y evidencia.
- [ ] Verificar LUKS, cifrado de disco y posibilidad de recuperación; documentar si falta.
- [ ] Inventariar puertos efectivos con `ss -tulpn` y consumidores de cada servicio.
- [ ] TD-008: verificar reglas nftables, Podman/netavark y efecto de recargas con rollback.
- [ ] TD-009: verificar desde otra máquina exposición LAN de Ollama :11434.
- [ ] Comprobar y endurecer SSH **si** está activo; sin perder acceso legítimo.
- [ ] TD-011: identificar consumidores de Tor antes de decidir su permanencia.
- [ ] Revisar credenciales pendientes y rotaciones sin revelar secretos.
- [ ] Formalizar y probar snapshots/rollback Btrfs, diferentes de Restic.
- [ ] Resolver o aceptar explícitamente el riesgo de TD-006/007 (imagen/restart Open WebUI) y TD-019 (permisos Stirling PDF).
- [ ] TD-018: pasar la auditoría defensiva asistida por agente **después** del hardening tradicional, con allowlist, evidencia y revalidación.
- [ ] Registrar evidencia de host real, rollback y cualquier riesgo aceptado; revalidar servicios afectados.

**Gate de salida:** no basta con marcar casillas ni actualizar Markdown; se requieren pruebas del host, recuperación disponible y ausencia de riesgos críticos no aceptados. El cierre del gate habilita trabajar físicamente en SDE, pero no lo certifica.

### Excepción temporal autorizada — inicio reversible de SDE (19-12-2026)

El usuario autorizó iniciar únicamente la fase reversible Alpha 0.1 mientras el gate A de Seguridad #2 permanece pendiente. El alcance autorizado se limita al inventario, respaldo pre-SDE, verificación de hashes, simulación de restauración y prueba aislada sobre un destino temporal. No autoriza aplicar cambios visuales en la sesión, LightDM, paneles, pantallas, red, energía ni hardware. La excepción no cierra Seguridad #2 ni certifica SDE; antes de aplicar cambios al escritorio se exigirá un respaldo válido y rollback probado, y se revisará cualquier riesgo crítico nuevo.

**Autorización adicional (19-12-2026):** el usuario aprobó un smoke test reversible de recuperación con archivos descartables bajo `~/.local/state`; no autorizó modificar XFCE/LightDM ni aplicar cambios visuales. El ensayo pasó y limpió su área temporal. Esta aprobación no amplía la excepción a la implementación visual.

**Extensión de excepción (19-12-2026):** el usuario autorizó continuar sin cerrar Seguridad #2 con un único primer incremento visual, reversible y con rollback probado: wallpaper SDE en la pantalla eDP-1. No amplía autorización a temas, paneles, Picom, login, pantallas, red, energía ni hardware. El riesgo aceptado se limita a ese cambio de preferencia XFCE de usuario.

**Ampliación solicitada por el usuario (19-12-2026):** continuar con la apariencia de usuario XFCE para terminar el escritorio sin cerrar Seguridad #2, cada cambio con checkpoint y rollback comprobado. Se mantienen fuera de alcance LightDM/login, cambios root del sistema, red, energía y hardware. La aceptación y riesgos restantes se registrarán por incremento.

## B · PRIORIDAD 2 — SDE 1.0 (PLANEACIÓN TERMINADA; IMPLEMENTACIÓN PENDIENTE)

**Issue:** [#1 — SDE](https://github.com/ArgenisPadill/SineOS/issues/1).
**Fuentes:** [roadmap específico](../Architecture/SDE-Implementation-Roadmap.md) y [Definition of Done](../Architecture/SDE-Definition-of-Done-1.0.md).
**Método de ejecución aprobado (22-10-2026):** entregas incrementales con apoyo de Codex, cada una funcional, reversible y validada; Alpha 0.1 prioriza recuperación y rollback antes de funciones visuales. La aceptación de Alphas no equivale a certificar SDE 1.0 (C0–C12). [Regla completa](../Architecture/SDE-Implementation-Roadmap.md#regla-aprobada--entregas-incrementales-con-codex-22-10-2026). **No adelanta el gate de Seguridad ni modifica la precedencia A → B → C → D → E → F.**

- [x] Congelar diseño funcional SDE 1.0, decisiones UX, requisitos de recovery, especificaciones Alpha 0.1 y criterios C0–C12.
- [x] Inicio limitado de Alpha 0.1 autorizado por excepción documentada (19-12-2026); Seguridad #2 sigue pendiente.
- [x] Inventario de archivos y checkpoint local pre-SDE; SHA-256, dry-run y copia restaurada aislada aprobados. Evidencia: [avance Alpha 0.1](SDE-Alpha-0.1-Recovery-Progress.md).
- [ ] Completar apariencia XFCE SDE, integrar ledger y rollback global. Wallpaper, acento del panel, Rofi, Picom y notificaciones ya se aplicaron por componentes con rollback/estados verificados; validación externa queda diferida por decisión del usuario. LightDM/login y el gate de Seguridad #2 siguen pendientes.
- [ ] Implementación controlada: sesión/login, escritorio visual, displays, red/dispositivos, privacidad, impresión, salud, configuración y launcher, siguiendo fases específicas de SDE.
- [ ] Certificación final en hardware de referencia C0–C12, rendimiento, rollback, desinstalación y release reproducible.
- [ ] Registrar riesgos y elementos diferidos a SDE 1.1 sin declararlos entregados.

**Aclaración:** el script XFCE reproducible y el DR ya validados no significan que SDE 1.0 esté instalado o certificado.

## C · PRIORIDAD 3 — Oracle Cloud + n8n + Minecraft (PLANIFICADO; POST-SDE)

**Issue:** [#5 — Oracle / n8n / Minecraft](https://github.com/ArgenisPadill/SineOS/issues/5). **Diseño:** [plan de arquitectura](../Architecture/Oracle-Cloud-n8n-Minecraft-Planning.md).

- [ ] Finalizar gates A y B; no comenzar instalaciones antes de certificar SDE 1.0.
- [ ] Inventariar cuenta e infraestructura OCI previamente usada para Minecraft: VM (si existe), región, cuota Always Free, volúmenes, red, IP, reglas y facturación. **No borrar recursos por defecto.**
- [ ] Confirmar factibilidad de alojamiento externo gratuito 24/7 (sin SLA garantizado); si no hay capacidad, registrar bloqueo y alternativas sin asumir pagos.
- [ ] Diseñar dos instancias aisladas: **n8n local** en Podman SineOS para Ollama/Obsidian/segundo cerebro; **n8n externo** en OCI para webhooks, correo, Telegram, WhatsApp mediante API y apps web.
- [ ] Evaluar el alojamiento separado de Minecraft Java en la misma VM, con límites de recursos y prioridad de servicio para n8n.
- [ ] Validar licencias: n8n Community gratuito pero **fair-code, no OSI open source**; comparar opción OSI si procede. Verificar costos externos de APIs y cuota OCI.
- [ ] Implementar **sólo después de una decisión técnica**: acceso seguro, TLS, firewall de OCI+host, secretos, backup externo, restore probado, monitoreo, pruebas de disponibilidad y riesgo aceptado.

**Estado actual:** decisión y backlog documentados; no existe confirmación de VM operativa ni despliegue de n8n o Minecraft.

## D · PRIORIDAD 4 — Reproducibilidad y deuda operativa restante (PENDIENTE; POST-ORACLE)

Las 15 TD vigentes se mantienen **exclusivamente** en [Technical-Debt](Technical-Debt.md), no se renumeran ni cierran aquí. Algunas TD de seguridad se priorizan en A; las no críticas quedan ordenadas después de SDE.

- [ ] Instalación integral reproducible de SineOS sobre Debian 13 limpio, distinta de DR certificado.
- [ ] Inventario global versionado de dependencias y matriz de compatibilidad.
- [ ] Procedimiento integral de actualización, rollback y troubleshooting general por capas.
- [ ] TD-015: formalizar procedimiento de migración.
- [ ] Instalación reproducible de Podman Desktop, Obsidian y Miyo.
- [ ] Documentar instalación, servicios/timers de monitoreo y ruleset nftables saneado; no publicar secretos.
- [ ] TD-025: portabilidad del auditor `sineos-audit.sh` y detección dinámica de raíz.
- [ ] TD-014: revisar `apt autoremove --dry-run`, sin eliminación automática.
- [ ] TD-012: actualizar Miyo CLI/AppImage con rollback.
- [ ] TD-013: benchmark semántico multinota de Miyo.
- [ ] TD-017: templates técnicos Incidencia / Procedimiento / ADR del Vault.
- [ ] Completar runbooks específicos del auditor, firewall, Stirling PDF y Open WebUI.

**Regla:** si un pendiente resulta ser necesario para seguridad, disponibilidad o un gate SDE, se adelanta a A/B y no espera esta fase.

## E · PRIORIDAD 5 — SLDE base modular (PLANIFICADO; POST-D)

**Issue:** [#3 — SLDE](https://github.com/ArgenisPadill/SineOS/issues/3). **Diseño:** [SLDE-Planning](../Architecture/SLDE-Planning.md).

- [ ] Congelar alcance, política de seguridad, matriz nativo / Podman / VM / remoto y presupuesto de recursos.
- [ ] Diseñar manifiestos por herramienta, catálogo sin duplicaciones y detección del software instalado.
- [ ] Prototipo ligero de SineOS LaboratoryManager, sin demonios residentes innecesarios.
- [ ] Gate de instalación opcional: requisitos, estado, pruebas, backup/restore, desinstalación y rollback.
- [ ] Piloto con herramienta sencilla, mediciones reales y recuperación validada.

## F · PRIORIDAD 6 — Despliegue gradual de los 16 módulos SLDE (PENDIENTE)

- [ ] E1: Desarrollo (04), Matemáticas/Estadística (09), Ofimática (11), Certificaciones (15).
- [ ] E2: Bases de Datos (03), Ingeniería de Software (05), Comunicación (12).
- [ ] E3: Redes (01), Sistemas Operativos (02), Ciberseguridad (06), Cloud/DevOps (07), Virtualización/Servidores (08), Electrónica/Hardware (10).
- [ ] E4: Ciencia de Datos (13), Procesamiento de Imágenes (14), IA Local ampliada (16).

### Registro complementario de SLDE-11: fidelidad Word/Excel (16-10-2026)

- [ ] Estudiar la compatibilidad de plantillas universitarias en Debian 13 con [plan de evaluación de Office](../Architecture/Office-Compatibility-Planning.md) y [seguimiento #7](https://github.com/ArgenisPadill/SineOS/issues/7). Iniciar por diagnóstico de suites actuales y considerar QEMU/KVM/libvirt + Windows/Office legítimos, con WinApps como integración opcional **solo tras pruebas y autorización**.
- **Estado original (16-10):** estudio sin implementación; corresponde al diagnóstico previo al piloto posterior. Se preserva para trazabilidad.
- **Actualización del 17-10:** el usuario ejecutó y validó **un piloto local excepcional** de Windows 11 + Office 2024 sobre Podman rootless y RemoteApp FreeRDP 3.32.1. [Registro de pruebas y pendientes](SineOS-Office-Pilot-2026-10-17.md) y [issue #7](https://github.com/ArgenisPadill/SineOS/issues/7), con ejecución rastreada en [#8 — RAIL](https://github.com/ArgenisPadill/SineOS/issues/8) y [#9 — recuperación/seguridad](https://github.com/ArgenisPadill/SineOS/issues/9). **No es implantación ni certificación oficial de SLDE-11, no cierra gates, no altera los 16 módulos ni la precedencia A → B → C → D → E → F.**

Los módulos se instalan **bajo demanda**. Los laboratorios privilegiados, la seguridad ofensiva y las cargas GPU se aíslan o se derivan a máquinas remotas cuando corresponda.

## Fuentes de verdad y cambios de estado

| Información | Fuente principal |
|---|---|
| Orden de proyectos e iniciativas | Este roadmap + issue #4 |
| Estado global validado | `Documentation/Lifecycle/15-Estado-actual.md` |
| Deuda técnica real (TD) | `Documentation/Operations/Technical-Debt.md` |
| Riesgos y gate de seguridad | `Documentation/Security/Security-Baseline.md` + issue #2 |
| SDE | Issue #1 y `Documentation/Architecture/SDE-*.md` |
| Oracle / n8n / Minecraft (prioridad 3) | Issue #5 y `Documentation/Architecture/Oracle-Cloud-n8n-Minecraft-Planning.md` |
| SineOS Office (piloto local SLDE-11 no certificado) | Issue #7, `Documentation/Architecture/Office-Compatibility-Planning.md` y `Documentation/Operations/SineOS-Office-Pilot-2026-10-17.md` |
| SLDE | Issue #3 y `Documentation/Architecture/SLDE-Planning.md` |
| Historial de cambios | `CHANGELOG.md` |

No confundir «planificado», «implementado», «validado» y «certificado». Los cierres reales requieren evidencia y actualización documental coherente. No se alteran sistemas, credenciales, imágenes, servicios ni datos durante este registro.
