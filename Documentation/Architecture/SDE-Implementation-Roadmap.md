# SDE — Roadmap de implementación 1.0

**Fecha de decisión:** 07-10-2026  
**Estado:** orden de implementación congelado  
**Issue maestro:** https://github.com/ArgenisPadill/SineOS/issues/1

## Regla aprobada — entregas incrementales con Codex (22-10-2026)

**Jerarquía normativa:** esta regla particular implementa en SDE el [Lineamiento general de ingeniería y entregas verificables de SineOS](Engineering-Delivery-Standard.md), obligatorio para todos los componentes. Los gates de SDE son adicionales y no se reducen.

**Decisión de método de ejecución, no una modificación de la arquitectura congelada.** La implementación de SDE 1.0 se organizará en **entregas pequeñas, funcionales, verificables y reversibles**, asistidas por Codex. No es necesario terminar las trece fases para comenzar a utilizar partes del nuevo escritorio que ya hayan sido aceptadas, siempre que no comprometan el XFCE funcional existente.

- **Gate previo inalterado:** no ejecutar cambios físicos de SDE en la laptop hasta completar el gate de Seguridad #2 (o documentar y autorizar explícitamente los riesgos aceptados conforme al roadmap). La asistencia de Codex **no** salta ese requisito.
- **Alpha 0.1, primero seguridad de cambio:** preflight, inventario, copia comprobada, restauración en seco, propiedad de archivos, instalación/transacción, desinstalación y rollback. La Alpha 0.1 **no tiene obligación de cambiar el aspecto visual**; debe demostrar recuperabilidad.
- **Incrementos visuales y funcionales posteriores:** ofrecer resultados visibles y utilizables tan pronto como las dependencias y pruebas lo permitan; mantener degradación elegante y *fallback* XFCE para lo todavía no implementado. No adelantar módulos que dependan de recuperación, sesión o infraestructura aún no validada.
- **Cadencia por entrega:** (1) definir alcance y criterios de aceptación; (2) establecer baseline y checkpoint recuperable; (3) Codex prepara cambios revisables; (4) validar estáticamente, ejecutar pruebas controladas y probar rollback; (5) validar con usuario sobre hardware real; (6) documentar evidencia y decidir adoptar, corregir o revertir. **No avanzar a la siguiente entrega riesgosa con una regresión sin resolver.**
- **Regresión obligatoria:** preservar inicio de sesión, escritorio, pantallas, red/VPN, energía, audio, dispositivos, permisos, integridad de Debian y aplicaciones existentes. En caso de fallo, volver al último estado funcional probado.
- **Codex es asistente, no certificador:** código y automatización pueden acelerar preparación y diagnóstico, pero las comprobaciones de hardware, usabilidad, reinicio/hibernación y recuperación requieren evidencia real y aceptación del usuario. No declarar PASS a partir de simulaciones o reportes no ejecutados.
- **Estimaciones de tiempo:** orientativas y revisables por incremento; no prometer fechas ni convertir estimaciones previas en compromisos. La certificación SDE 1.0 exige **C0–C12 completos**, aunque existan Alphas utilizables.
- **Gobernanza:** preservar la arquitectura, especificaciones de Alpha 0.1, orden general de las 13 fases, decisión SDE/SLDE y prioridades del roadmap; toda excepción requiere aprobación expresa y registro. Nada de reescribir el diseño congelado por el mero uso de Codex.

**Criterio de avance:** cada entrega debe **funcionar, ser reversible y tener pruebas demostrables antes de continuar**.

## Regla de ejecución

SDE se implementa en orden de riesgo:

> recuperación → sesión → escritorio → pantallas → hardware e integración → configuración → certificación.

No se avanza a una fase que pueda romper el sistema si la fase anterior todavía no tiene rollback funcional.

# Fases

## Fase 1 — Recovery y respaldo pre-SDE

Implementar primero:
- snapshot/respaldo completo de XFCE actual;
- respaldo de LightDM, Picom, TLP, panel, atajos y wallpaper;
- rollback;
- Modo seguro;
- Last Known Good / Último estado funcional;
- recuperación local;
- recuperación desde release/tag/commit certificado;
- recuperación offline.

## Fase 2 — Base de sesión

- Plymouth;
- LightDM + Slick Greeter;
- pantalla de bloqueo SineOS;
- `Super+L`;
- hibernación al cerrar tapa;
- validación después de reanudar;
- apagado/reinicio gráfico.

## Fase 3 — Base visual

- tema;
- iconos;
- cursor;
- wallpaper SineOS;
- panel superior;
- dock;
- tipografía;
- Picom;
- OSD;
- notificaciones;
- materiales y movimiento.

Alpha 0.1 aplicó wallpaper, acento GTK/panel, launcher Rofi, Picom con fallback a XFWM y tema/posición de notificaciones. Cursor y tema base preexistentes se conservaron. La configuración leída confirma Docklike en el panel y snapping a bordes de XFWM, pero no certifica sus estados visuales. OSD, Reduced Motion, Snap Preview, consistencia CSD/SSD, reglas fullscreen/maximizado y Safe Areas siguen pendientes de implementación/validación. Login y validación de monitores externos también siguen pendientes.

## Fase 4 — Pantallas

- `Super+P`;
- duplicar;
- extender;
- solo pantalla interna;
- transacción con rollback;
- recuperación de ventanas;
- DPI y resoluciones;
- proyectores;
- Safe Areas.

Alpha 0.1 usa XFCE Display Settings como backend para la primera prueba transaccional: su confirmación temporizada revierte cambios si no se mantienen. SDE todavía debe envolver esta capacidad con sus estados Mantener/Revertir y validar salidas en hardware físico.

## Fase 5 — Red y conectividad

- Wi-Fi guardado;
- 3 reintentos;
- Ethernet prioritario;
- failover a Wi-Fi;
- VPN con 3 reintentos;
- portal cautivo;
- Firefox para autenticación;
- coordinación con DNS cifrado y VPN.

## Fase 6 — Bluetooth, USB y almacenamiento

- reconexión Bluetooth;
- cambio automático de audio;
- montaje USB;
- indicador en barra;
- expulsión segura;
- avisos de espacio;
- SMART;
- protección de almacenamiento crítico.

## Fase 7 — Audio, cámara, micrófono y privacidad

- permisos sensibles;
- indicadores de uso;
- ubicación;
- captura/compartición;
- acceso remoto;
- bitácora de sesiones;
- autorizaciones Polkit temporales.

## Fase 8 — Impresión y escaneo

- instalación guiada;
- hoja de prueba SineOS;
- consumibles;
- mantenimiento;
- escaneo;
- OCR multidioma;
- PDF buscable;
- revisión antes de guardar.

## Fase 9 — Actualizaciones

- `apt update` al iniciar;
- agrupación por impacto;
- seguridad crítica;
- políticas de batería;
- límite hotspot 250 MB;
- puntos de restauración de 2 semanas;
- reportes de fallo.

## Fase 10 — Salud y diagnóstico

- batería;
- temperatura;
- ventiladores;
- RAM;
- CPU;
- GPU;
- SMART;
- sistema de archivos;
- aplicaciones congeladas;
- reportes de 6 meses;
- respaldo prioritario cuando corresponda.

## Fase 11 — Configuración de SineOS

- panel central de configuración;
- Apariencia;
- Pantallas;
- Audio;
- Red;
- Mouse y teclado;
- Notificaciones;
- Energía;
- Accesibilidad;
- Atajos;
- Privacidad;
- Aplicaciones;
- Sistema;
- configuración avanzada opcional;
- puntos ligeros de restauración de **7 días** para cambios avanzados importantes;
- reversión automática solo ante fallas críticas inmediatas;
- recomendación de revertir si hay inestabilidad pero el sistema sigue utilizable.

## Fase 12 — Rofi / launcher / acciones

SDE 1.0:
- aplicaciones;
- acciones del sistema;
- configuración;
- carpetas frecuentes.

No incluir indexador pesado de archivos en 1.0.

Alpha 0.1 prepara el launcher visual de aplicaciones (`sineos-launcher` + tema Rofi), con Appfinder como fallback, entradas para Configuración y Pantallas de XFCE, bloqueo de sesión y carpetas frecuentes, y un helper limitado a carpetas conocidas. El usuario instaló y validó Super+R, Chrome y las entradas de Configuración, Pantallas, bloqueo y carpetas. Otras acciones del sistema quedan pendientes.

## Fase 13 — Certificación final

- C0 a C12 según `SDE-Definition-of-Done-1.0.md`;
- hardware físico de referencia;
- hibernación/reanudación;
- HDMI;
- rollback;
- reinstalación;
- consumo RAM/CPU/GPU;
- documentación final;
- sin necesidad de laboratorio de máquinas virtuales para certificación de hardware.

# Elementos diferibles a 1.1 o módulo posterior

- Carpetas protegidas;
- pantalla inalámbrica si no existe backend suficientemente estable;
- Overview completo si no pasa estabilidad/rendimiento;
- búsqueda amplia de archivos;
- normalización sofisticada de iconos externos;
- historial avanzado de notificaciones;
- wallpapers distintos por monitor.

## Overview

`Super+Tab` puede entrar en SDE 1.0 solo si la implementación elegida supera pruebas de estabilidad, rendimiento y recuperación.

Si no:
- conservar fallback funcional de XFWM/Alt+Tab;
- mover Overview completo a versión posterior.

## Pantalla inalámbrica

`Super+P` conserva la opción **Pantalla inalámbrica**.

Si el módulo no está instalado/certificado:
- informar que no está disponible;
- nunca afectar HDMI, DisplayPort o XRandR.

# Criterio de inicio de implementación

La construcción de Alpha 0.1 comienza únicamente después de:
- documentación consolidada;
- Definition of Done 1.0 congelada;
- manifiesto técnico inicial de paquetes/dependencias;
- recuperación pre-SDE definida.

## Regla final

> Primero se demuestra que SineOS puede volver atrás; después se le permite cambiar el escritorio.
