#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
DATA_HOME=${XDG_DATA_HOME:-"$HOME/.local/share"}
STATE_HOME=${XDG_STATE_HOME:-"$HOME/.local/state"}
APP_DIR="$DATA_HOME/applications"
HELPER_DIR="$HOME/.local/libexec/sineos-desktop"
STATE_DIR="$STATE_HOME/sineos-desktop/launcher-user"
MANIFEST="$STATE_DIR/manifest.tsv"
ACTION=${1:-status}

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

entries=(
    sineos-settings.desktop
    sineos-display-settings.desktop
    sineos-lock.desktop
    sineos-documents.desktop
    sineos-downloads.desktop
    sineos-workspace.desktop
)

case "$ACTION" in
    install)
        [[ -d "$ROOT_DIR/applications" && -f "$ROOT_DIR/sineos-open-folder" ]] || die 'faltan archivos fuente del launcher.'
        [[ ! -e "$MANIFEST" ]] || die "ya existe un manifiesto en $MANIFEST; usa status o uninstall primero."
        mkdir -p -- "$APP_DIR" "$HELPER_DIR" "$STATE_DIR"
        chmod 700 "$STATE_DIR"
        temporary=$(mktemp -d "$STATE_DIR/.install.XXXXXX")
        trap 'rm -rf -- "$temporary"' EXIT
        staged=()
        staged+=("$temporary/sineos-open-folder")
        install -m 0644 "$ROOT_DIR/sineos-open-folder" "${staged[0]}"
        for name in "${entries[@]}"; do
            source="$ROOT_DIR/applications/$name"
            [[ -f "$source" ]] || die "falta $source"
            destination="$APP_DIR/$name"
            [[ ! -e "$destination" ]] || die "ya existe $destination; no se sobrescribe."
            if [[ "$name" == sineos-documents.desktop ]]; then folder=Documents
            elif [[ "$name" == sineos-downloads.desktop ]]; then folder=Downloads
            elif [[ "$name" == sineos-workspace.desktop ]]; then folder=Workspace
            else folder=; fi
            if [[ -n "$folder" ]]; then
                staged_file="$temporary/$name"
                sed "s|/usr/lib/sineos-desktop/sineos-open-folder|$HELPER_DIR/sineos-open-folder|" "$source" > "$staged_file"
                staged+=("$staged_file")
            else
                staged+=("$source")
            fi
        done

        created=()
        rollback_partial() {
            for path in "${created[@]}"; do rm -f -- "$path"; done
            rm -f -- "$MANIFEST"
        }
        trap 'rollback_partial; rm -rf -- "$temporary"' ERR
        install -m 0644 "${staged[0]}" "$HELPER_DIR/sineos-open-folder"
        created+=("$HELPER_DIR/sineos-open-folder")
        : > "$MANIFEST"
        printf '%s\n' "$HELPER_DIR/sineos-open-folder" >> "$MANIFEST"
        for index in "${!entries[@]}"; do
            name=${entries[$index]}
            destination="$APP_DIR/$name"
            install -m 0644 "${staged[$((index + 1))]}" "$destination"
            created+=("$destination")
            printf '%s\n' "$destination" >> "$MANIFEST"
        done
        chmod 600 "$MANIFEST"
        if command -v update-desktop-database >/dev/null 2>&1; then update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true; fi
        trap - ERR EXIT
        rm -rf -- "$temporary"
        printf 'Instalado para el usuario. Manifiesto: %s\n' "$MANIFEST"
        ;;
    uninstall)
        [[ -f "$MANIFEST" ]] || die 'no hay manifiesto de instalación propio.'
        while IFS= read -r path; do
            [[ -n "$path" ]] || continue
            case "$path" in "$HOME/.local/libexec/sineos-desktop/"*|"$APP_DIR/"*) ;; *) die 'manifiesto contiene una ruta fuera del alcance permitido.' ;; esac
            [[ -f "$path" ]] || continue
            if [[ "$path" == */sineos-open-folder ]]; then
                source="$ROOT_DIR/sineos-open-folder"
            else
                source="$ROOT_DIR/applications/$(basename -- "$path")"
            fi
            if [[ "$path" == "$APP_DIR/sineos-documents.desktop" ]]; then folder=Documents
            elif [[ "$path" == "$APP_DIR/sineos-downloads.desktop" ]]; then folder=Downloads
            elif [[ "$path" == "$APP_DIR/sineos-workspace.desktop" ]]; then folder=Workspace
            else folder=; fi
            if [[ -n "$folder" ]]; then expected=$(sed "s|/usr/lib/sineos-desktop/sineos-open-folder|$HELPER_DIR/sineos-open-folder|" "$source")
            else expected=$(cat "$source"); fi
            if [[ "$(sha256sum "$path" | cut -d' ' -f1)" == "$(printf '%s\n' "$expected" | sha256sum | cut -d' ' -f1)" ]]; then
                rm -f -- "$path"
            else
                printf 'Conservado porque fue editado: %s\n' "$path"
            fi
        done < "$MANIFEST"
        rm -f -- "$MANIFEST"
        if command -v update-desktop-database >/dev/null 2>&1 && [[ -d "$APP_DIR" ]]; then update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true; fi
        printf '%s\n' 'Retirada la integración de usuario; los archivos editados se conservaron.'
        ;;
    status)
        if [[ -f "$MANIFEST" ]]; then printf 'Instalación de usuario registrada: %s\n' "$MANIFEST"; else printf '%s\n' 'Integración de usuario no instalada.'; fi
        ;;
    *) die 'uso: install-sineos-launcher-user.sh {status|install|uninstall}' ;;
esac
