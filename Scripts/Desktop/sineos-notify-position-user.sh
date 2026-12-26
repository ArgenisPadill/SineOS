#!/usr/bin/env bash
set -euo pipefail

STATE_HOME=${XDG_STATE_HOME:-"$HOME/.local/state"}
STATE_DIR="$STATE_HOME/sineos-desktop/notify-position"
STATE_FILE="$STATE_DIR/state"
CHANNEL=xfce4-notifyd
PROPERTY=/notify-location
ACTION=${1:-status}

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
current_location() { xfconf-query -c "$CHANNEL" -p "$PROPERTY"; }

read_state() {
    [[ -f "$STATE_FILE" && ! -L "$STATE_FILE" ]] || die 'no hay un cambio de posición SDE registrado.'
    # This private file is written by this script with mode 0600.
    # shellcheck disable=SC1090
    source "$STATE_FILE"
    [[ "${schema:-}" == 1 && ( "${previous_present:-}" == 0 || "${previous_present:-}" == 1 ) ]] || die 'estado de posición inválido.'
    [[ "${previous_location:-}" =~ ^[a-z-]*$ ]] || die 'valor anterior inválido.'
}

case "$ACTION" in
    status)
        if value=$(current_location 2>/dev/null); then printf 'Notificaciones: %s\n' "$value"; else printf '%s\n' 'Notificaciones: posición predeterminada de XFCE'; fi
        if [[ -f "$STATE_FILE" ]]; then printf '%s\n' 'Cambio SDE reversible registrado.'; else printf '%s\n' 'Sin cambio de posición SDE registrado.'; fi
        ;;
    bottom-left)
        [[ "${XDG_SESSION_TYPE:-}" == x11 ]] || die 'se requiere una sesión XFCE/X11.'
        command -v xfconf-query >/dev/null || die 'falta xfconf-query.'
        [[ ! -e "$STATE_FILE" ]] || die 'ya hay un cambio registrado; usa status o rollback.'
        previous_present=0
        previous_location=''
        if value=$(current_location 2>/dev/null); then previous_present=1; previous_location=$value; fi
        mkdir -p -- "$STATE_DIR"
        chmod 700 "$STATE_DIR"
        umask 077
        printf 'schema=1\nprevious_present=%q\nprevious_location=%q\n' "$previous_present" "$previous_location" > "$STATE_FILE"
        chmod 600 "$STATE_FILE"
        if [[ "$previous_present" == 1 ]]; then
            if ! xfconf-query -c "$CHANNEL" -p "$PROPERTY" -s bottom-left; then rm -f -- "$STATE_FILE"; die 'XFCE rechazó el cambio; no se guardó un rollback incompleto.'; fi
        else
            if ! xfconf-query -c "$CHANNEL" -p "$PROPERTY" -n -t string -s bottom-left; then rm -f -- "$STATE_FILE"; die 'XFCE rechazó el cambio; no se guardó un rollback incompleto.'; fi
        fi
        if [[ "$(current_location)" != bottom-left ]]; then
            if [[ "$previous_present" == 1 ]]; then xfconf-query -c "$CHANNEL" -p "$PROPERTY" -s "$previous_location" >/dev/null 2>&1 || true
            else xfconf-query -c "$CHANNEL" -p "$PROPERTY" -r >/dev/null 2>&1 || true; fi
            rm -f -- "$STATE_FILE"
            die 'XFCE no confirmó la posición; se restauró el valor previo.'
        fi
        printf '%s\n' 'Notificaciones ubicadas abajo a la izquierda. Rollback: bash sineos-notify-position-user.sh rollback'
        if command -v notify-send >/dev/null 2>&1; then notify-send --expire-time=5000 'SineOS' 'Prueba de posición segura de notificaciones' || true; fi
        ;;
    rollback)
        read_state
        [[ "$(current_location 2>/dev/null || true)" == bottom-left ]] || die 'la posición actual cambió; se conserva el estado para evitar sobrescribir el ajuste manual.'
        if [[ "$previous_present" == 1 ]]; then
            xfconf-query -c "$CHANNEL" -p "$PROPERTY" -s "$previous_location"
        else
            xfconf-query -c "$CHANNEL" -p "$PROPERTY" -r
        fi
        rm -f -- "$STATE_FILE"
        printf '%s\n' 'Se restauró la posición anterior de notificaciones.'
        ;;
    *) die 'uso: sineos-notify-position-user.sh {status|bottom-left|rollback}' ;;
esac
