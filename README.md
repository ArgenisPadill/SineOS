# SineOS

**SineOS** es un entorno personal de infraestructura, administración de sistemas, desarrollo y conocimiento construido sobre Debian GNU/Linux.

El proyecto busca mantener un entorno reproducible, documentado, modular y recuperable, evitando depender de configuraciones manuales difíciles de reconstruir.

> La mejor IA no es el modelo más pesado, sino la que soporta el equipo de cómputo.

## Objetivos

SineOS busca integrar en una misma arquitectura:

- administración de sistemas Linux;
- infraestructura reproducible;
- contenedores rootless;
- bases de datos;
- desarrollo de software;
- automatización y auditoría;
- monitoreo;
- inteligencia artificial local y cloud;
- gestión estructurada del conocimiento;
- documentación técnica;
- recuperación y migración del entorno.

El proyecto está diseñado para evolucionar de manera incremental: cada componente debe poder documentarse, auditarse, mantenerse y eventualmente reconstruirse.

## Plataforma base

Entorno actualmente utilizado:

```text
Sistema operativo : Debian GNU/Linux 13 (Trixie)
Escritorio         : XFCE 4.20
Kernel             : Linux 6.12
Arquitectura       : x86_64
Filesystem         : Btrfs
Contenedores       : Podman rootless
Control de versiones: Git + GitHub
```

### Hardware principal

SineOS se desarrolla actualmente sobre una laptop Gateway GWTN141-10.

```text
CPU       : Intel Core i5-1135G7
Núcleos   : 4
Hilos     : 8
GPU       : Intel Iris Xe integrada
RAM       : 16 GB LPDDR4
SSD       : 512 GB SATA
Firmware  : UEFI
Secure Boot: habilitado
```

La arquitectura se diseña considerando los recursos reales del equipo y evitando desplegar servicios o modelos cuyo costo computacional no aporte un beneficio práctico.

## Arquitectura del repositorio

La estructura versionada actual es:

```text
SineOS/
├── Apps/
├── Containers/
├── Documentation/
├── Scripts/
├── .gitignore
├── CHANGELOG.md
└── README.md
```

Las responsabilidades se dividen actualmente en:

- **Apps:** aplicaciones propias de SineOS. Actualmente incluye NetworkPrivacy y SineOS · Mantenimiento.
- **Containers:** definiciones reproducibles de los servicios desplegados mediante Podman. Los datos persistentes, respaldos, secretos y logs permanecen fuera de Git.
- **Documentation:** arquitectura, operación, seguridad y registro técnico.
- **Scripts:** auditoría, diagnóstico, mantenimiento y automatización, incluida la configuración visual reproducible de XFCE, monitoreo e instaladores de aplicaciones.

El índice general de documentación se encuentra en `Documentation/README.md`. El catálogo y ciclo de vida de automatizaciones se documenta en `Scripts/README.md` y `Documentation/Architecture/Script-Standard.md`.

Directorios adicionales como Ansible, Terraform, Lab, Foundation, Infrastructure o Platform podrán incorporarse cuando exista una implementación real que justifique versionarlos. No se mantienen directorios vacíos únicamente como scaffolding.

## Contenedores

SineOS utiliza **Podman rootless** como plataforma principal de contenedores.

La estructura general es:

```text
Containers/
├── stacks/
├── volumes/
├── backups/
├── configs/
├── secrets/
└── logs/
```

Los datos persistentes, secretos, respaldos y logs no deben incorporarse accidentalmente al repositorio Git.

Los stacks con definición operativa actual incluyen:

```text
postgres
open-webui
stirling-pdf
uptime-kuma
```

No se conservan stacks vacíos como scaffolding. Un servicio se incorpora a `Containers/stacks/` cuando existe una definición operativa que deba versionarse.
## PostgreSQL

La base de datos principal desplegada actualmente en SineOS es **PostgreSQL 18**.

Se ejecuta mediante Podman rootless y cuenta con:

- persistencia en el host;
- acceso publicado únicamente en `127.0.0.1`;
- arranque y detención manual desde Podman Desktop;
- usuario y base de datos propios de SineOS;
- almacenamiento separado del archivo de composición;
- validación de persistencia después de reinicios.

La información sensible, como contraseñas y archivos `.env`, no debe almacenarse en Git.

La configuración se encuentra en:

```text
Containers/stacks/postgres/
```

Los datos persistentes se mantienen fuera del seguimiento de Git.

## Inteligencia artificial

SineOS utiliza una arquitectura híbrida de IA basada en el principio:

> Local first → free cloud when useful → paid DeepSeek only when it adds value.

La arquitectura actualmente definida es:

```text
                    ┌──────────────┐
                    │   Obsidian   │
                    │ Source of    │
                    │    Truth     │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │     Miyo     │
                    │  Semantic    │
                    │    Index     │
                    └──────┬───────┘
                           │
                           ▼
                 ┌───────────────────┐
                 │ Copilot/OpenCode  │
                 │   Agent Layer     │
                 └─────────┬─────────┘
                           │
             ┌─────────────┼─────────────┐
             ▼             ▼             ▼
        Ollama/Qwen    Gemini Flash    DeepSeek
          Local           Cloud          Cloud
```

### Ollama

Ollama proporciona ejecución local de modelos para tareas privadas, simples y offline.

Modelos locales seleccionados:

```text
qwen3.5:2b
qwen2.5-coder:3b-instruct
```

Los modelos locales pequeños no se utilizan como agentes complejos cuando el costo del prompt, las herramientas y el contexto supera sus capacidades prácticas.

### Open WebUI

Open WebUI proporciona una interfaz local para interactuar con Ollama.

Configuración actual:

```text
http://127.0.0.1:3000
```

La comunicación con Ollama se realiza mediante:

```text
http://host.containers.internal:11434
```

El servicio utiliza persistencia dentro de la estructura de volúmenes de SineOS.

La imagen actualmente utiliza una etiqueta móvil y queda pendiente fijar una versión o digest antes de considerarla una configuración endurecida y reproducible.

### Gemini

Gemini 3.8 Flash funciona como modelo cloud principal para:

- contexto amplio;
- documentos;
- tareas agentic;
- integración con herramientas;
- consultas que exceden las capacidades prácticas de los modelos locales.

### DeepSeek

DeepSeek se utiliza como backend cloud de pago para tareas donde un modelo de mayor capacidad aporta valor adicional, especialmente razonamiento y programación.

La integración fue validada de extremo a extremo mediante:

```text
DeepSeek
   ↓
Copilot/OpenCode
   ↓
miyo-search
   ↓
Miyo CLI
   ↓
Servicio Miyo
   ↓
Índice semántico
   ↓
Obsidian Vault
```

### Proveedores descartados

Groq fue probado durante el desarrollo de la arquitectura.

La integración con Copilot/OpenCode presentó ciclos relacionados con la compactación del contexto utilizando los modelos evaluados, por lo que fue retirado de la arquitectura operativa.

No se agregan proveedores únicamente por disponer de una capa gratuita.

## Knowledge Vault

El conocimiento permanente de SineOS se administra mediante **Obsidian**.

El Vault se encuentra en:

```text
${SINEOS_VAULT}
```

El repositorio Git se encuentra en:

```text
${SINEOS_REPO}
```

Son componentes diferentes.

**El Vault no es un repositorio Git de SineOS.**

El repositorio contiene infraestructura y código.

El Vault contiene conocimiento, decisiones, procedimientos, incidencias y documentación académica y profesional.

Miyo proporciona búsqueda semántica sobre este conocimiento.

La arquitectura detallada está documentada en:

```text
Documentation/Architecture/Knowledge-Vault.md
```
## Sistema académico

SineOS incluye un sistema de gestión académica construido sobre Obsidian y Templater.

El núcleo académico tiene **siete plantillas funcionalmente validadas desde el 19-09-2026**:

```text
Materia.md
Unidad.md
Tarea.md
Actividad.md
Examen.md
Proyecto-Integrador.md
Etapa-Proyecto.md
```

El 09-10-2026 se prepararon dos **ampliaciones aditivas**, cuya ejecución real en el Vault todavía requiere certificación:

```text
Evaluacion.md       # examen o exposición
Plan de clase.md    # planeación institucional
```

Las entidades utilizan identificadores estables:

```text
MAT-YYYYMMDD-XXXX
UNI-YYYYMMDD-XXXX
TAR-YYYYMMDD-XXXX
ACT-YYYYMMDD-XXXX
EXA-YYYYMMDD-XXXX
PRO-YYYYMMDD-XXXX
ETA-YYYYMMDD-XXXX
EVA-YYYYMMDD-XXXX  # Evaluación nueva
PLC-YYYYMMDD-XXXX  # Plan de clase nuevo
```

El sistema implementa validación de relaciones padre-hijo, protección de notas estructurales, detección de duplicados, generación dinámica de directorios y reglas de evaluación.

La documentación del núcleo original y de las dos nuevas plantillas se encuentra en:

- [Academic-Templates.md](Documentation/Operations/Academic-Templates.md): contratos y evidencia de las siete plantillas históricas.
- [Academic-Templates-Extensions.md](Documentation/Operations/Academic-Templates-Extensions.md): Evaluación (EVA), Plan de clase (PLC), instalación mediante **Templater → Template Hotkeys → Ctrl + P**, compatibilidad y pruebas pendientes.

Los archivos ejecutables se colocan en `01-Sistema/Templates/` del Vault separado del repositorio. GitHub **documenta**, pero no instala ni respalda automáticamente esas notas.

## Auditoría

SineOS dispone de herramientas propias de auditoría y diagnóstico.

El auditor actualmente desarrollado inspecciona, entre otros:

- sistema operativo y kernel;
- hardware;
- almacenamiento y Btrfs;
- memoria y swap;
- APT y paquetes;
- servicios systemd;
- journal;
- red;
- seguridad básica;
- Git y GitHub;
- SSH;
- Podman;
- contenedores SineOS;
- PostgreSQL;
- XFCE;
- audio;
- dispositivos de entrada;
- SMART;
- procesos y recursos;
- entorno de usuario.

El auditor está diseñado para diagnóstico y evita modificar deliberadamente la configuración del sistema.

Los reportes generados no deben incorporarse automáticamente al historial de Git.

## Seguridad

SineOS adopta una estrategia de seguridad por capas.

La arquitectura prevista contempla:

1. baseline y hardening del sistema operativo;
2. control de acceso obligatorio mediante AppArmor;
3. firewall;
4. SSH;
5. aislamiento mediante Podman rootless;
6. gestión de secretos;
7. cifrado y almacenamiento;
8. snapshots y recuperación;
9. monitoreo y auditoría;
10. VPN y privacidad cuando sean necesarias;
11. gestión de credenciales;
12. backup y recuperación ante desastres.

No todas estas capas se consideran actualmente terminadas.

Las configuraciones pendientes se documentan como deuda técnica en lugar de presentarlas como controles ya implementados.

## Estado actual

Componentes validados o funcionales:

- Debian GNU/Linux 13 como plataforma base;
- Btrfs;
- Git y acceso a GitHub mediante SSH;
- Podman rootless;
- PostgreSQL 18 con persistencia y backup/restauración validados;
- Disaster Recovery completo validado sobre Debian 13 limpio;
- Ollama;
- Open WebUI;
- Obsidian;
- Miyo;
- búsqueda semántica local;
- integración agentic con el Vault;
- Gemini como backend cloud principal;
- DeepSeek como backend adicional;
- arquitectura académica;
- siete templates académicos originales validados y dos ampliaciones (Evaluación y Plan de clase) documentadas, pendientes de certificación de ejecución real en el Vault;
- configuración visual reproducible de XFCE con barra superior translúcida, Dock auto-ocultable, tema, iconos y tipografías documentadas;
- firewall nftables activo con política de entrada restrictiva;
- Proton VPN validado con DNS propio durante la conexión;
- DNSCrypt integrado por perfil de NetworkManager para redes de confianza;
- NetworkPrivacy v0.3 para activar/restaurar DNSCrypt por red y mostrar el estado de Proton VPN;
- lanzador de NetworkPrivacy integrado al menú Internet de XFCE.

## Servicios locales y monitoreo

| Componente | Estado observado el 18-12-2026 | Acceso configurado |
|---|---|---|
| PostgreSQL 18 | `sineos-postgres`: detenido (`Exited (0)`) | `127.0.0.1:5432` |
| Open WebUI | `sineos-open-webui`: detenido (`Exited (0)`) | `127.0.0.1:3000` |
| Stirling PDF | `sineos-stirling-pdf`: detenido (`Exited (0)`) | `127.0.0.1:8080` |
| Uptime Kuma | Sin contenedor en Podman; definición Compose conservada | `127.0.0.1:3001` (configurado, no activo) |
| Ollama 0.34.0 | Servicio del host; no comprobado en esta captura de Podman | `*:11434`, protegido por nftables |
| DNSCrypt | Servicio del host; no comprobado en esta captura de Podman | `127.0.2.1:53` |
| Tor | Servicio del host, en revisión; no comprobado en esta captura de Podman | `127.0.0.1:9050` |

La captura de `podman ps -a` también mostró un contenedor Windows `sineos-office-windows` detenido (`Exited (0)`) y un contenedor auxiliar de pruebas de Stirling detenido. Uptime Kuma no estaba presente; su archivo `Containers/stacks/uptime-kuma/compose.yaml` permanece versionado como configuración disponible, no como servicio desplegado. Las URL y los detalles de los monitores Push son históricos y no demuestran que Uptime Kuma siga operativo.

El procedimiento completo de recuperación ante desastre validado está documentado en `Documentation/Recovery/Disaster-Recovery.md`.

## Prioridades y proyectos planificados

**Orden obligatorio actualizado (09-10-2026):** terminar **Seguridad** → implementar y certificar **SDE 1.0** (aún sin implementación física) → plan de **Oracle Cloud + n8n local/externo + Minecraft** (prioridad 3, no implementado) → reproducibilidad y evolución modular SLDE.

El [roadmap maestro](Documentation/Operations/Project-Roadmap.md) y [issue #4](https://github.com/ArgenisPadill/SineOS/issues/4) consolidan el orden de trabajo; seguridad [#2](https://github.com/ArgenisPadill/SineOS/issues/2) y SDE [#1](https://github.com/ArgenisPadill/SineOS/issues/1) son gates previos. Se agrega como prioridad 3 la iniciativa híbrida **Oracle Cloud Always Free + automatizaciones n8n y Minecraft opcional**, documentada en [plan de arquitectura](Documentation/Architecture/Oracle-Cloud-n8n-Minecraft-Planning.md) y [issue #5](https://github.com/ArgenisPadill/SineOS/issues/5). Se mantiene **pendiente**, sin VM OCI verificada ni despliegues. La continuidad 24/7 es objetivo, no garantía gratuita.

Se incorpora **SLDE**, SineOS Laboratory & Development Environment, con 16 módulos *propuestos*, **sin implementar ni instalar**, documentados en [SLDE-Planning](Documentation/Architecture/SLDE-Planning.md) y [issue #3](https://github.com/ArgenisPadill/SineOS/issues/3).

El [estudio de compatibilidad](Documentation/Architecture/Office-Compatibility-Planning.md) de Word/Excel originó, posteriormente, un **piloto local funcional de Office** (17-10-2026): Windows 11 + Office LTSC 2024 aislados mediante Podman/QEMU-KVM y aplicaciones Word/Excel/PowerPoint mostradas en XFCE mediante FreeRDP 3.32.1. Se validó el intercambio Samba y DOCX mediante Thunar; quedan pendientes gestión RAIL, copias restaurables, permisos, rendimiento y certificación. Consultar el [registro técnico y de reanudación](Documentation/Operations/SineOS-Office-Pilot-2026-10-17.md) y [issue #7](https://github.com/ArgenisPadill/SineOS/issues/7). **Esto no equivale a un componente SLDE implementado ni modifica el roadmap vigente.** El [estado local del 18-12-2026](Documentation/Operations/SineOS-Office-Workstation-Update-2026-12-18.md) registra que el uso actual se hace desde el escritorio completo de Windows, se retiraron los accesos directos individuales de Office en Debian y se conservaron los de LibreOffice/ONLYOFFICE. El reenvío de cámara y audio se configuró en FreeRDP y sigue pendiente de validación en una nueva conexión.

Los proyectos planeados no sustituyen [deuda técnica](Documentation/Operations/Technical-Debt.md) ni evidencias de validación. La operación y los servicios actuales no se alteran por esta decisión documental.

## Trabajo pendiente

- fijar versión/digest de Open WebUI y retirar `restart: unless-stopped` mediante recreación controlada;
- determinar si Tor tiene consumidores reales;
- validar Ollama desde otro dispositivo de la LAN;
- revisar `flush ruleset` de nftables frente a Podman/netavark;
- completar auditoría de AppArmor;
- revisar manualmente candidatos de `apt autoremove`;
- formalizar la política de snapshots y resolver la portabilidad del restore de Uptime Kuma (TD-024);
- formalizar actualización de Miyo y continuar benchmarks semánticos;
- crear templates de Incidencia, Procedimiento y ADR.

## Evolución tecnológica controlada

**Directriz arquitectónica adoptada el 11-10-2026; implementación diferida.** SineOS debe poder evaluar lenguajes, frameworks, runtimes y estándares futuros sin sacrificar su filosofía, estabilidad, seguridad, rendimiento, compatibilidad o recuperación. **La tecnología se adapta a SineOS y no a la tendencia del momento.** No se autorizan migraciones, nuevos toolchains ni reemplazos por esta decisión.

La [política de evolución tecnológica](Documentation/Architecture/Technology-Evolution-Policy.md) define los invariantes, criterios de evaluación, compatibilidad y reversión, y cataloga Rust, Mojo, Zig, Gleam, Odin, MoonBit, Hare, Carbon y Koka como **candidatos de estudio, no dependencias**. Su implementación se considera únicamente después de concluir los compromisos vigentes y consolidar una base estable. **Se mantiene íntegro el roadmap existente** y las decisiones congeladas de Seguridad, SDE y SLDE.

## Lineamiento general de ingeniería — regla de oro (22-10-2026)

> **Cada cambio de SineOS debe aportar valor, funcionar con pruebas demostrables y permitir volver al último estado funcional antes de continuar, de manera proporcional a su riesgo.**

Es una **norma transversal**, no solo para SDE u Office: aplica a seguridad, desarrollo, escritorio, contenedores, servicios, bases de datos, herramientas, IA, automatización y recuperación. El trabajo se divide en entregas incrementales, verificables y reversibles; las mejoras parciales pueden aceptarse sin declarar completo un proyecto. Codex y otros agentes aceleran tareas, pero no sustituyen pruebas reales ni autorización.

**Fuente normativa:** [Lineamiento general de ingeniería y entregas verificables](Documentation/Architecture/Engineering-Delivery-Standard.md). **Instrucciones para agentes:** [AGENTS.md](AGENTS.md).

No autoriza instalar ni modificar sistemas por sí mismo, ni altera prioridades, diseños congelados, gates o criterios específicos de certificación.

## Skills de IA y trabajo con Codex

**Colaboración multiagente (planeación futura):** [plan de orquestación de Codex para SineOS](Documentation/AI/Multiagent-Codex-Planning.md) y [seguimiento #11](https://github.com/ArgenisPadill/SineOS/issues/11). Se propone un coordinador con hasta tres especialistas para análisis y revisión independientes. **Pendiente de configurar y probar en Codex CLI local**; no autoriza cambios a Debian ni salta la prioridad de Seguridad.

SineOS conserva una [biblioteca especializada de Agent Skills](Documentation/AI/Agent-Skills/README.md) para investigar habilidades públicas compatibles con Codex y estandarizar flujos de auditoría, depuración, verificación y revisión de skills de terceros. Las habilidades internas están en [`.agents/skills/`](.agents/skills/) y se rigen por [AGENTS.md](AGENTS.md). **No se han instalado skills externas ni modificado Debian por esta investigación.**

## Principios del proyecto

SineOS sigue cinco principios fundamentales:

**Reproducibilidad**
Una configuración importante debe poder reconstruirse.

**Documentación**
Una decisión técnica relevante debe quedar explicada.

**Seguridad**
Los secretos y datos persistentes no pertenecen al repositorio.

**Pragmatismo**
Las herramientas se seleccionan según el valor que aportan y los recursos reales disponibles.

**Usabilidad operativa**
Cuando una operación recurrente del propio sistema depende innecesariamente de ejecutar comandos manuales y una interfaz aporta una mejora real, SineOS prioriza una utilidad nativa, ligera, documentada e instalable. Para herramientas pequeñas en Debian/XFCE, el patrón preferente es Python 3 + GTK3/PyGObject, utilizando las interfaces nativas del sistema. La decisión completa está documentada en `Documentation/Architecture/Native-Applications.md`.

---

SineOS es un proyecto personal en evolución. Los componentes marcados como pendientes o experimentales no deben interpretarse como configuraciones de producción terminadas.
