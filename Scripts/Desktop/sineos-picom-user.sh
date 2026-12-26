#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
CONFIG_SOURCE="$SCRIPT_DIR/sineos-picom-alpha-01.conf"
SESSION_TEMPLATE="$SCRIPT_DIR/sineos-picom-session-start.sh.in"
CONFIG_HOME=${XDG_CONFIG_HOME:-"$HOME/.config"}
STATE_HOME=${XDG_STATE_HOME:-"$HOME/.local/state"}
CONFIG_DIR="$CONFIG_HOME/sineos-desktop"
CONFIG_TARGET="$CONFIG_DIR/picom-alpha-01.conf"
AUTOSTART_DIR="$CONFIG_HOME/autostart"
AUTOSTART_TARGET="$AUTOSTART_DIR/sineos-picom.desktop"
HELPER_DIR="$HOME/.local/libexec/sineos-desktop"
SESSION_TARGET="$HELPER_DIR/picom-session-start.sh"
STATE_DIR="$STATE_HOME/sineos-desktop/picom-persistent"
MANIFEST="$STATE_DIR/manifest"
ACTION=${1:-status}

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
xfwm_value() { xfconf-query -c xfwm4 -p /general/use_compositing; }
set_xfwm_value() { xfconf-query -c xfwm4 -p /general/use_compositing -s "$1" >/dev/null; }
hash_file() { sha256sum "$1" | cut -d' ' -f1; }

read_manifest() {
    [[ -f "$MANIFEST" && ! -L "$MANIFEST" ]] || die 'no hay una instalación Picom SDE registrada.'
    # This private state file is written by this script with mode 0600.
    # shellcheck disable=SC1090
    source "$MANIFEST"
    [[ "${schema:-}" == 1 && ( "${previous_compositing:-}" == true || "${previous_compositing:-}" == false ) ]] || die 'manifiesto inválido.'
    [[ "${config_hash:-}" =~ ^[0-9a-f]{64}$ && "${session_hash:-}" =~ ^[0-9a-f]{64}$ && "${autostart_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'hashes inválidos en el manifiesto.'
}

case "$ACTION" in
    status)
        if [[ -f "$MANIFEST" ]]; then
            printf 'Picom SDE persistente: instalado\n'
            printf 'XFWM compositing: %s\n' "$(xfwm_value 2>/dev/null || printf desconocido)"
            printf 'Picom PID: %s\n' "$(pgrep -x picom 2>/dev/null || printf ausente)"
        else
            printf '%s\n' 'Picom SDE persistente: no instalado'
        fi
        ;;
    install)
        [[ "${XDG_SESSION_TYPE:-}" == x11 ]] || die 'inicia sesión con XFCE/X11 antes de instalar Picom SDE.'
        command -v picom >/dev/null || die 'instala primero el paquete Debian picom.'
        command -v xfconf-query >/dev/null || die 'falta xfconf-query.'
        command -v pgrep >/dev/null || die 'falta pgrep.'
        [[ -f "$CONFIG_SOURCE" && -f "$SESSION_TEMPLATE" ]] || die 'faltan recursos Picom SDE.'
        [[ ! -e "$MANIFEST" ]] || die 'Picom SDE ya está instalado; usa status o uninstall.'
        [[ -z "$(pgrep -x picom 2>/dev/null || true)" ]] || die 'ya hay un proceso Picom; no se tocará.'
        for path in "$CONFIG_TARGET" "$SESSION_TARGET" "$AUTOSTART_TARGET"; do [[ ! -e "$path" ]] || die "no se sobrescribe configuración existente: $path"; done
        previous=$(xfwm_value) || die 'no se pudo leer XFWM.'
        [[ "$previous" == true || "$previous" == false ]] || die "valor XFWM inesperado: $previous"
        mkdir -p -- "$CONFIG_DIR" "$AUTOSTART_DIR" "$HELPER_DIR" "$STATE_DIR"
        chmod 700 "$STATE_DIR"
        temporary=$(mktemp -d "$STATE_DIR/.install.XXXXXX")
        trap 'rm -rf -- "$temporary"' EXIT
        install -m 0644 "$CONFIG_SOURCE" "$temporary/config"
        sed -e "s|@CONFIG_PATH@|$CONFIG_TARGET|g" -e "s|@STATE_DIR@|$STATE_DIR|g" \
            -e "s|@PREVIOUS_COMPOSITING@|$previous|g" "$SESSION_TEMPLATE" > "$temporary/session-start"
        cat > "$temporary/autostart" <<EOF
[Desktop Entry]
Type=Application
Name=SineOS Picom compositor
Comment=Start the SineOS X11 compositor with XFWM fallback
Exec=/bin/sh $SESSION_TARGET
Terminal=false
OnlyShowIn=XFCE;
X-GNOME-Autostart-enabled=true
EOF
        created=()
        undo_partial() {
            [[ "$previous" != true ]] || set_xfwm_value true || true
            for path in "${created[@]}"; do rm -f -- "$path"; done
            rm -f -- "$MANIFEST"
        }
        trap 'undo_partial; rm -rf -- "$temporary"' ERR
        install -m 0644 "$temporary/config" "$CONFIG_TARGET"; created+=("$CONFIG_TARGET")
        install -m 0755 "$temporary/session-start" "$SESSION_TARGET"; created+=("$SESSION_TARGET")
        install -m 0644 "$temporary/autostart" "$AUTOSTART_TARGET"; created+=("$AUTOSTART_TARGET")
        config_hash=$(hash_file "$CONFIG_TARGET")
        session_hash=$(hash_file "$SESSION_TARGET")
        autostart_hash=$(hash_file "$AUTOSTART_TARGET")
        umask 077
        printf 'schema=1\nprevious_compositing=%q\nconfig_hash=%q\nsession_hash=%q\nautostart_hash=%q\n' \
            "$previous" "$config_hash" "$session_hash" "$autostart_hash" > "$MANIFEST"
        chmod 600 "$MANIFEST"
        if [[ "$previous" == true ]]; then set_xfwm_value false; fi
        if ! /bin/sh "$SESSION_TARGET"; then
            undo_partial
            die 'Picom no arrancó; se ejecutó fallback XFWM y rollback de instalación.'
        fi
        trap - ERR EXIT
        rm -rf -- "$temporary"
        printf 'Picom SDE instalado con inicio automático. Revierte con: bash %q uninstall\n' "$(realpath "${BASH_SOURCE[0]}")"
        ;;
    uninstall)
        read_manifest
        current=$(xfwm_value) || die 'no se puede leer XFWM; no se modificó nada.'
        [[ "$current" == false || ( "$current" == true && "$previous_compositing" == true ) ]] || die 'XFWM cambió desde la instalación; se conserva todo para evitar pisar cambios.'
        [[ -f "$CONFIG_TARGET" && "$(hash_file "$CONFIG_TARGET")" == "$config_hash" ]] || die "configuración editada o ausente: $CONFIG_TARGET"
        [[ -f "$SESSION_TARGET" && "$(hash_file "$SESSION_TARGET")" == "$session_hash" ]] || die "helper editado o ausente: $SESSION_TARGET"
        [[ -f "$AUTOSTART_TARGET" && "$(hash_file "$AUTOSTART_TARGET")" == "$autostart_hash" ]] || die "autostart editado o ausente: $AUTOSTART_TARGET"
        pid_file="$STATE_DIR/picom.pid"
        if [[ -f "$pid_file" ]]; then
            pid=$(cat "$pid_file")
            [[ "$pid" =~ ^[0-9]+$ ]] || die 'PID registrado inválido.'
            if kill -0 "$pid" 2>/dev/null; then
                process_name=$(ps -p "$pid" -o comm= 2>/dev/null | tr -d ' ' || true)
                [[ "$process_name" != picom ]] || kill "$pid"
            fi
        fi
        rm -f -- "$AUTOSTART_TARGET" "$SESSION_TARGET" "$CONFIG_TARGET" "$pid_file"
        [[ "$previous_compositing" != true ]] || set_xfwm_value true
        rm -f -- "$MANIFEST"
        printf '%s\n' 'Picom SDE retirado; se restauró el valor previo de XFWM.'
        ;;
    *) die 'uso: sineos-picom-user.sh {status|install|uninstall}' ;;
esac
