# 10 — Servicios locales y comprobaciones

**Estado:** Servicios locales documentados; comprobaciones bajo demanda.

## Componentes

```text
Stirling PDF  -> 127.0.0.1:8080
Open WebUI    -> 127.0.0.1:3000
PostgreSQL    -> 127.0.0.1:5432
```

Los stacks se ejecutan con Podman rootless y se inician manualmente desde Podman Desktop.

## Red interna para Stirling PDF

```bash
podman network exists sineos-monitoring || podman network create sineos-monitoring
podman network inspect sineos-monitoring
```

## Stirling PDF

```bash
cd "$HOME/Workspace/SineOS/Containers/stacks/stirling-pdf"
podman-compose -f compose.yaml config
podman-compose -f compose.yaml pull
podman-compose -f compose.yaml up -d
curl -I http://127.0.0.1:8080
```

Stirling PDF usa la imagen validada `2.14.3-fat`, idioma `es-ES` y login deshabilitado para uso local.

## Comprobaciones locales

```bash
cd "$HOME/Workspace/SineOS"
./Scripts/Monitoring/check-open-webui.sh
./Scripts/Monitoring/check-postgresql.sh
```

Ambos scripts consultan directamente el servicio local y devuelven un código distinto de cero si no responde. No requieren servicio de monitoreo remoto ni URLs Push.

Las unidades de usuario antiguas que ejecutaban estas comprobaciones cada 30 segundos fueron retiradas junto con Uptime Kuma.
