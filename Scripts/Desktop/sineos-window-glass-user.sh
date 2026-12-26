#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
CONFIG_SOURCE="$SCRIPT_DIR/sineos-picom-alpha-01.conf"
CONFIG_HOME=${XDG_CONFIG_HOME:-"$HOME/.config"}
STATE_HOME=${XDG_STATE_HOME:-"$HOME/.local/state"}
CONFIG_DIR="$CONFIG_HOME/sineos-desktop"
CONFIG_TARGET="$CONFIG_DIR/picom-alpha-01.conf"
SESSION_TARGET="$HOME/.local/libexec/sineos-desktop/picom-session-start.sh"
BASE_STATE_DIR="$STATE_HOME/sineos-desktop/picom-persistent"
BASE_MANIFEST="$BASE_STATE_DIR/manifest"
STATE_DIR="$STATE_HOME/sineos-desktop/window-glass"
BACKUP="$STATE_DIR/picom-alpha-01.conf.before"
STATE="$STATE_DIR/manifest"
ACTION=${1:-status}

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
hash_file() { sha256sum "$1" | cut -d' ' -f1; }

read_base_manifest() {
    [[ -f "$BASE_MANIFEST" && ! -L "$BASE_MANIFEST" ]] || die 'Picom persistente no está instalado.'
    # This private manifest is written by sineos-picom-user.sh with mode 0600.
    # shellcheck disable=SC1090
    source "$BASE_MANIFEST"
    [[ "${schema:-}" == 1 && ( "${previous_compositing:-}" == true || "${previous_compositing:-}" == false ) ]] || die 'manifiesto Picom inválido.'
    [[ "${config_hash:-}" =~ ^[0-9a-f]{64}$ && "${session_hash:-}" =~ ^[0-9a-f]{64}$ && "${autostart_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'hashes Picom inválidos.'
    [[ -f "$CONFIG_TARGET" && ! -L "$CONFIG_TARGET" && "$(hash_file "$CONFIG_TARGET")" == "$config_hash" ]] || die 'la configuración de Picom cambió manualmente; se conserva.'
    [[ -f "$SESSION_TARGET" && "$(hash_file "$SESSION_TARGET")" == "$session_hash" ]] || die 'el inicio gestionado de Picom cambió; se conserva.'
}

write_base_manifest() {
    local new_hash=$1
    printf 'schema=1\nprevious_compositing=%q\nconfig_hash=%q\nsession_hash=%q\nautostart_hash=%q\n' \
        "$previous_compositing" "$new_hash" "$session_hash" "$autostart_hash" > "$BASE_MANIFEST.new"
    chmod 600 "$BASE_MANIFEST.new"
    mv -f -- "$BASE_MANIFEST.new" "$BASE_MANIFEST"
}

restart_picom() {
    local pid args attempt
    while read -r pid; do
        [[ -n "$pid" ]] || continue
        args=$(ps -p "$pid" -o args= 2>/dev/null || true)
        [[ "$args" == *"$CONFIG_TARGET"* ]] || die "Picom PID $pid usa otra configuración; no se detuvo."
        kill -TERM "$pid" 2>/dev/null || true
        for attempt in {1..30}; do
            kill -0 "$pid" 2>/dev/null || break
            sleep 0.1
        done
        kill -0 "$pid" 2>/dev/null && die 'Picom no terminó; no se reemplazó.'
    done < <(pgrep -x picom 2>/dev/null || true)
    XDG_SESSION_TYPE=x11 /bin/sh "$SESSION_TARGET"
    pgrep -x picom >/dev/null || die 'Picom no quedó activo; XFWM quedó como respaldo.'
}

case "$ACTION" in
    status)
        if [[ -f "$STATE" ]]; then
            # This private manifest is written by this installer with mode 0600.
            # shellcheck disable=SC1090
            source "$STATE"
            if [[ "${schema:-}" == 1 && -f "$CONFIG_TARGET" && "$(hash_file "$CONFIG_TARGET")" == "${applied_hash:-}" ]]; then
                printf '%s\n' 'Ventanas redondeadas con transparencia leve y halo azul: activas.'
            else
                printf '%s\n' 'Estilo de ventana registrado, pero la configuración cambió.'
            fi
        else
            printf '%s\n' 'Estilo global de ventanas: no instalado.'
        fi
        ;;
    install)
        [[ "${XDG_SESSION_TYPE:-x11}" == x11 ]] || die 'se requiere una sesión XFCE/X11.'
        command -v picom >/dev/null || die 'falta Picom.'
        command -v xfconf-query >/dev/null || die 'falta xfconf-query.'
        [[ -f "$CONFIG_SOURCE" && ! -L "$CONFIG_SOURCE" ]] || die 'falta la configuración Picom SineOS.'
        [[ -f "$SESSION_TARGET" && ! -L "$SESSION_TARGET" ]] || die 'falta el inicio persistente de Picom.'
        [[ ! -e "$STATE" && ! -e "$BACKUP" ]] || die 'el estilo ya está gestionado; usa status o rollback.'
        read_base_manifest
        mkdir -p -- "$STATE_DIR"
        chmod 700 "$STATE_DIR"
        previous_mode=$(stat -c '%a' "$CONFIG_TARGET")
        previous_hash=$config_hash
        install -m 0600 "$CONFIG_TARGET" "$BACKUP"
        install -m "$previous_mode" "$CONFIG_SOURCE" "$CONFIG_TARGET.new"
        mv -f -- "$CONFIG_TARGET.new" "$CONFIG_TARGET"
        applied_hash=$(hash_file "$CONFIG_TARGET")
        if ! picom --config "$CONFIG_TARGET" --diagnostics >/dev/null 2>&1; then
            install -m "$previous_mode" "$BACKUP" "$CONFIG_TARGET"
            rm -f -- "$BACKUP"
            rmdir -- "$STATE_DIR" 2>/dev/null || true
            die 'Picom rechazó la configuración; se restauró el archivo anterior.'
        fi
        write_base_manifest "$applied_hash"
        umask 077
        printf 'schema=1\nprevious_mode=%q\nprevious_hash=%q\napplied_hash=%q\n' \
            "$previous_mode" "$previous_hash" "$applied_hash" > "$STATE"
        chmod 600 "$STATE"
        if ! restart_picom; then
            install -m "$previous_mode" "$BACKUP" "$CONFIG_TARGET"
            write_base_manifest "$previous_hash"
            restart_picom || true
            rm -f -- "$BACKUP" "$STATE"
            rmdir -- "$STATE_DIR" 2>/dev/null || true
            die 'No se pudo activar el nuevo Picom; se restauró la configuración anterior.'
        fi
        printf 'Ventanas redondeadas con transparencia leve y halo azul difuso. Rollback: bash %q rollback\n' "$(realpath "${BASH_SOURCE[0]}")"
        ;;
    rollback)
        [[ -f "$STATE" && ! -L "$STATE" && -f "$BACKUP" && ! -L "$BACKUP" ]] || die 'no hay un estilo de ventana registrado.'
        # This private manifest is written by this installer with mode 0600.
        # shellcheck disable=SC1090
        source "$STATE"
        [[ "${schema:-}" == 1 && "${previous_mode:-}" =~ ^[0-7]{3,4}$ && "${previous_hash:-}" =~ ^[0-9a-f]{64}$ && "${applied_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'manifiesto de ventanas inválido.'
        [[ -f "$CONFIG_TARGET" && ! -L "$CONFIG_TARGET" && "$(hash_file "$CONFIG_TARGET")" == "$applied_hash" ]] || die 'Picom cambió después de instalar el estilo; se conserva.'
        [[ "$(hash_file "$BACKUP")" == "$previous_hash" ]] || die 'la copia previa de Picom cambió; se conserva.'
        read_base_manifest
        [[ "$config_hash" == "$applied_hash" ]] || die 'el manifiesto Picom cambió; se conserva.'
        install -m "$previous_mode" "$BACKUP" "$CONFIG_TARGET.rollback"
        mv -f -- "$CONFIG_TARGET.rollback" "$CONFIG_TARGET"
        write_base_manifest "$previous_hash"
        restart_picom
        rm -f -- "$BACKUP" "$STATE"
        rmdir -- "$STATE_DIR" 2>/dev/null || true
        printf '%s\n' 'Se restauró la configuración anterior de ventanas y Picom.'
        ;;
    *) die 'uso: sineos-window-glass-user.sh {status|install|rollback}' ;;
esac
