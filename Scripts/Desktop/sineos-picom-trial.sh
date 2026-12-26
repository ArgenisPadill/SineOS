#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
CONFIG="$SCRIPT_DIR/sineos-picom-alpha-01.conf"
STATE_HOME=${XDG_STATE_HOME:-"$HOME/.local/state"}
STATE_DIR="$STATE_HOME/sineos-desktop/picom-trial"
STATE_FILE="$STATE_DIR/state"
ACTION=${1:-status}
TOKEN=${2:-}
MODE=${3:-manual}
CHANNEL=xfwm4
PROPERTY=/general/use_compositing

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
xfwm_compositing() { xfconf-query -c "$CHANNEL" -p "$PROPERTY"; }
set_xfwm_compositing() { xfconf-query -c "$CHANNEL" -p "$PROPERTY" -s "$1" >/dev/null; }

read_state() {
    [[ -f "$STATE_FILE" && ! -L "$STATE_FILE" ]] || die 'no hay un ensayo Picom activo.'
    # This private file is created by this script with mode 0600.
    # shellcheck disable=SC1090
    source "$STATE_FILE"
    [[ -n "${trial_token:-}" && -n "${previous_compositing:-}" && -n "${picom_pid:-}" && -n "${timer_pid:-}" ]] || die 'estado de ensayo incompleto.'
    [[ "$trial_token" == "$TOKEN" ]] || die 'el token no coincide con el ensayo activo.'
}

rollback() {
    read_state
    current=$(xfwm_compositing) || die 'no se puede leer el estado actual de XFWM; no se cambió nada.'
    if [[ "$current" == false ]]; then
        if kill -0 "$picom_pid" 2>/dev/null; then
            process_name=$(ps -p "$picom_pid" -o comm= 2>/dev/null | tr -d ' ' || true)
            [[ "$process_name" != picom ]] || kill "$picom_pid"
        fi
        [[ "$previous_compositing" != true ]] || set_xfwm_compositing true
    elif [[ "$current" == true && "$previous_compositing" == true ]]; then
        if kill -0 "$picom_pid" 2>/dev/null; then
            process_name=$(ps -p "$picom_pid" -o comm= 2>/dev/null | tr -d ' ' || true)
            [[ "$process_name" != picom ]] || kill "$picom_pid"
        fi
    else
        die "XFWM cambió durante el ensayo ($current); se preserva el estado para revisión."
    fi
    if [[ "$MODE" != timer ]] && kill -0 "$timer_pid" 2>/dev/null; then kill "$timer_pid" 2>/dev/null || true; fi
    rm -f -- "$STATE_FILE"
    printf '%s\n' 'Rollback completado: se restauró el compositor XFWM anterior.'
}

case "$ACTION" in
    status)
        if [[ -f "$STATE_FILE" ]]; then printf 'Ensayo Picom activo: %s\n' "$STATE_FILE"; else printf '%s\n' 'No hay ensayo Picom activo.'; fi
        if command -v xfconf-query >/dev/null 2>&1; then printf 'XFWM compositing: %s\n' "$(xfwm_compositing 2>/dev/null || printf desconocido)"; fi
        if command -v pgrep >/dev/null 2>&1; then printf 'Picom PID: %s\n' "$(pgrep -x picom 2>/dev/null || printf ausente)"; fi
        ;;
    trial)
        [[ "${XDG_SESSION_TYPE:-}" == x11 ]] || die 'se requiere una sesión XFCE/X11 confirmada.'
        command -v xfconf-query >/dev/null || die 'falta xfconf-query.'
        command -v picom >/dev/null || die 'falta Picom; instala el paquete Debian picom.'
        command -v pgrep >/dev/null || die 'falta pgrep.'
        [[ -f "$CONFIG" ]] || die "no se encontró $CONFIG"
        [[ ! -e "$STATE_FILE" ]] || die 'ya hay un ensayo activo; ejecuta rollback o status.'
        [[ -z "$(pgrep -x picom 2>/dev/null || true)" ]] || die 'ya hay un proceso Picom; no se tocará.'
        previous=$(xfwm_compositing) || die 'no se pudo leer el estado del compositor XFWM.'
        [[ "$previous" == true || "$previous" == false ]] || die "valor XFWM inesperado: $previous"
        mkdir -p -- "$STATE_DIR"
        chmod 700 "$STATE_DIR"
        token="$(date +%s)-$RANDOM-$RANDOM"
        if [[ "$previous" == true ]]; then set_xfwm_compositing false; fi
        if ! picom --daemon --config "$CONFIG"; then
            [[ "$previous" != true ]] || set_xfwm_compositing true
            die 'Picom no inició; se restauró XFWM.'
        fi
        picom_pid=''
        for _ in {1..20}; do
            picom_pid=$(pgrep -x picom 2>/dev/null | head -n1 || true)
            [[ -n "$picom_pid" ]] && break
            sleep 0.25
        done
        if [[ -z "$picom_pid" ]]; then
            [[ "$previous" != true ]] || set_xfwm_compositing true
            die 'Picom no permaneció activo; se restauró XFWM.'
        fi
        umask 077
        printf 'trial_token=%q\nprevious_compositing=%q\npicom_pid=%q\ntimer_pid=%q\n' \
            "$token" "$previous" "$picom_pid" 0 > "$STATE_FILE"
        chmod 600 "$STATE_FILE"
        script_path=$(realpath "${BASH_SOURCE[0]}")
        nohup bash -c 'sleep 45; exec bash "$1" rollback "$2" timer' _ "$script_path" "$token" </dev/null >/dev/null 2>&1 &
        timer_pid=$!
        printf 'trial_token=%q\nprevious_compositing=%q\npicom_pid=%q\ntimer_pid=%q\n' \
            "$token" "$previous" "$picom_pid" "$timer_pid" > "$STATE_FILE"
        printf 'Picom activo temporalmente por 45 segundos (PID %s). Rollback disponible: bash %q rollback %q\n' "$picom_pid" "$script_path" "$token"
        ;;
    rollback)
        [[ -n "$TOKEN" ]] || die 'uso: sineos-picom-trial.sh rollback <token>'
        rollback
        ;;
    *) die 'uso: sineos-picom-trial.sh {status|trial|rollback <token>}' ;;
esac
