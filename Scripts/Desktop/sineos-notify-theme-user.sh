#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
SOURCE="$SCRIPT_DIR/notifications/gtk.css"
THEME_DIR="$HOME/.themes/SineOS/xfce-notify-4.0"
TARGET="$THEME_DIR/gtk.css"
STATE_HOME=${XDG_STATE_HOME:-"$HOME/.local/state"}
STATE_DIR="$STATE_HOME/sineos-desktop/notify-theme"
MANIFEST="$STATE_DIR/manifest"
ACTION=${1:-status}

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
hash_file() { sha256sum "$1" | cut -d' ' -f1; }

case "$ACTION" in
    status)
        if [[ -f "$MANIFEST" && -f "$TARGET" ]]; then printf '%s\n' 'Tema SineOS de notificaciones instalado.'; else printf '%s\n' 'Tema SineOS de notificaciones no instalado.'; fi
        ;;
    install)
        [[ -f "$SOURCE" ]] || die 'falta el CSS de origen.'
        [[ ! -e "$TARGET" && ! -e "$MANIFEST" ]] || die 'ya existe un tema o manifiesto; no se sobrescribe.'
        mkdir -p -- "$THEME_DIR" "$STATE_DIR"
        chmod 700 "$STATE_DIR"
        install -m 0644 "$SOURCE" "$TARGET"
        umask 077
        printf 'schema=1\ncss_hash=%q\n' "$(hash_file "$TARGET")" > "$MANIFEST"
        chmod 600 "$MANIFEST"
        printf 'Tema instalado. Selecciónalo en xfce4-notifyd-config: %s\n' "$TARGET"
        ;;
    uninstall)
        [[ -f "$MANIFEST" && ! -L "$MANIFEST" ]] || die 'no hay instalación registrada.'
        # This private file is created by this installer with mode 0600.
        # shellcheck disable=SC1090
        source "$MANIFEST"
        [[ "${schema:-}" == 1 && "${css_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'manifiesto inválido.'
        [[ -f "$TARGET" && "$(hash_file "$TARGET")" == "$css_hash" ]] || die 'el tema fue editado o ya no coincide; se conserva.'
        rm -f -- "$TARGET" "$MANIFEST"
        printf '%s\n' 'Tema retirado. Si estaba seleccionado, elige otro tema en xfce4-notifyd-config.'
        ;;
    *) die 'uso: sineos-notify-theme-user.sh {status|install|uninstall}' ;;
esac
