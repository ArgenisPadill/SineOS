#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
SOURCE="$SCRIPT_DIR/applications-menu.css"
GTK_DIR="$HOME/.config/gtk-3.0"
TARGET="$GTK_DIR/gtk.css"
STATE_HOME=${XDG_STATE_HOME:-"$HOME/.local/state"}
STATE_DIR="$STATE_HOME/sineos-desktop/applications-menu"
BACKUP="$STATE_DIR/gtk.css.before"
MANIFEST="$STATE_DIR/manifest"
BEGIN_MARKER='/* BEGIN SINEOS APPLICATIONS MENU GLASS */'
END_MARKER='/* END SINEOS APPLICATIONS MENU GLASS */'
ACTION=${1:-status}

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
hash_file() { sha256sum "$1" | cut -d' ' -f1; }
restart_panel() { xfce4-panel -r; }

case "$ACTION" in
    status)
        if [[ -f "$MANIFEST" && -f "$TARGET" ]] && rg -qF "$BEGIN_MARKER" "$TARGET"; then
            printf '%s\n' 'Cristal y brillo del menú de Aplicaciones: activo.'
        else
            printf '%s\n' 'Cristal y brillo del menú de Aplicaciones: no instalados.'
        fi
        ;;
    install)
        [[ -f "$SOURCE" && ! -L "$SOURCE" ]] || die 'falta el estilo glass de origen.'
        [[ -f "$TARGET" && ! -L "$TARGET" ]] || die 'no se encontró gtk.css o es un enlace simbólico.'
        if [[ -f "$MANIFEST" || -e "$BACKUP" ]]; then
            die 'ya hay un estado registrado; consulta status o rollback.'
        fi
        if rg -qF "$BEGIN_MARKER" "$TARGET"; then
            die 'gtk.css ya contiene un bloque SineOS para este menú.'
        fi
        mkdir -p -- "$STATE_DIR"
        chmod 700 "$STATE_DIR"
        install -m 0600 "$TARGET" "$BACKUP"
        previous_mode=$(stat -c '%a' "$TARGET")
        {
            printf '\n%s\n' "$BEGIN_MARKER"
            cat -- "$SOURCE"
            printf '\n%s\n' "$END_MARKER"
        } >> "$TARGET"
        applied_hash=$(hash_file "$TARGET")
        umask 077
        printf 'schema=1\nprevious_mode=%q\napplied_hash=%q\n' "$previous_mode" "$applied_hash" > "$MANIFEST"
        chmod 600 "$MANIFEST"
        if ! restart_panel; then
            install -m "$previous_mode" "$BACKUP" "$TARGET"
            rm -f -- "$BACKUP" "$MANIFEST"
            die 'no se pudo reiniciar el panel; gtk.css fue restaurado.'
        fi
        printf '%s\n' 'Cristal y brillo aplicados al menú de Aplicaciones y a los demás menús GTK. Rollback: bash sineos-appmenu-glass-user.sh rollback'
        ;;
    update)
        [[ -f "$MANIFEST" && ! -L "$MANIFEST" && -f "$BACKUP" && ! -L "$BACKUP" ]] || die 'no hay una instalación gestionada que actualizar.'
        # This private manifest is written by this installer with mode 0600.
        # shellcheck disable=SC1090
        source "$MANIFEST"
        [[ "${schema:-}" == 1 && "${previous_mode:-}" =~ ^[0-7]{3,4}$ && "${applied_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'manifiesto inválido.'
        [[ -f "$TARGET" && ! -L "$TARGET" && "$(hash_file "$TARGET")" == "$applied_hash" ]] || die 'gtk.css cambió después de la instalación; se conserva.'
        [[ -f "$SOURCE" && ! -L "$SOURCE" ]] || die 'falta el estilo glass de origen.'
        python3 - "$TARGET" "$SOURCE" "$TARGET.new" "$BEGIN_MARKER" "$END_MARKER" <<'PY'
from pathlib import Path
import sys

target, source, output, begin, end = sys.argv[1:]
data = Path(target).read_text()
css = Path(source).read_text().rstrip()
start = data.find(begin)
finish = data.find(end, start + len(begin)) if start >= 0 else -1
if start < 0 or finish < 0 or data.find(begin, start + 1) >= 0:
    raise SystemExit("ERROR: bloque gestionado ausente o duplicado.")
finish += len(end)
replacement = f"{begin}\n{css}\n{end}"
Path(output).write_text(data[:start] + replacement + data[finish:])
PY
        chmod "$previous_mode" "$TARGET.new"
        mv -f -- "$TARGET.new" "$TARGET"
        applied_hash=$(hash_file "$TARGET")
        umask 077
        printf 'schema=1\nprevious_mode=%q\napplied_hash=%q\n' "$previous_mode" "$applied_hash" > "$MANIFEST.new"
        chmod 600 "$MANIFEST.new"
        mv -f -- "$MANIFEST.new" "$MANIFEST"
        restart_panel
        printf '%s\n' 'Estilo del menú actualizado sin tocar el resto de gtk.css. Rollback: bash sineos-appmenu-glass-user.sh rollback'
        ;;
    rollback)
        [[ -f "$MANIFEST" && ! -L "$MANIFEST" && -f "$BACKUP" && ! -L "$BACKUP" ]] || die 'no hay un cambio registrado.'
        # This private manifest is written by this installer with mode 0600.
        # shellcheck disable=SC1090
        source "$MANIFEST"
        [[ "${schema:-}" == 1 && "${previous_mode:-}" =~ ^[0-7]{3,4}$ && "${applied_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'manifiesto inválido.'
        [[ -f "$TARGET" && ! -L "$TARGET" && "$(hash_file "$TARGET")" == "$applied_hash" ]] || die 'gtk.css cambió después de aplicar el estilo; se conserva.'
        install -m "$previous_mode" "$BACKUP" "$TARGET.rollback"
        mv -f -- "$TARGET.rollback" "$TARGET"
        rm -f -- "$BACKUP" "$MANIFEST"
        rmdir -- "$STATE_DIR" 2>/dev/null || true
        restart_panel
        printf '%s\n' 'Se restauró gtk.css al contenido anterior.'
        ;;
    *) die 'uso: sineos-appmenu-glass-user.sh {status|install|update|rollback}' ;;
esac
