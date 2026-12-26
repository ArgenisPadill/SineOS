#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
SOURCE="$SCRIPT_DIR/sineos-workspace-indicator.py"
LOCAL_BIN="$HOME/.local/bin"
TARGET="$LOCAL_BIN/sineos-workspace-indicator"
STATE_HOME=${XDG_STATE_HOME:-"$HOME/.local/state"}
STATE_DIR="$STATE_HOME/sineos-desktop/workspaces"
STATE="$STATE_DIR/manifest"
CHANNEL=xfce4-panel
PANEL_IDS=/panels/panel-1/plugin-ids
PLUGIN_ROOT=/plugins/plugin-
OLD_IDS=()
NEW_IDS=()
GENMON_IDS=(4 23 24 25)
ACTION=${1:-status}

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
hash_file() { sha256sum "$1" | cut -d' ' -f1; }
read_ids() {
    local output line
    output=$(xfconf-query -c "$CHANNEL" -p "$PANEL_IDS") || return 1
    ids=()
    while IFS= read -r line; do
        [[ "$line" =~ ^[0-9]+$ ]] && ids+=("$line")
    done <<< "$output"
    ((${#ids[@]} > 0))
}
encode_ids() { local IFS=,; printf '%s' "$*"; }
decode_ids() { local IFS=,; read -r -a ids <<< "$1"; }
set_ids() {
    local -a args=(-c "$CHANNEL" -p "$PANEL_IDS" -a)
    local id
    for id in "$@"; do args+=(-t int -s "$id"); done
    xfconf-query "${args[@]}" >/dev/null
}
set_value() {
    local property=$1 type=$2 value=$3
    if xfconf-query -c "$CHANNEL" -p "$property" >/dev/null 2>&1; then
        xfconf-query -c "$CHANNEL" -p "$property" -s "$value" >/dev/null
    else
        xfconf-query -c "$CHANNEL" -p "$property" -n -t "$type" -s "$value" >/dev/null
    fi
}
clear_property() { xfconf-query -c "$CHANNEL" -p "$1" -r >/dev/null 2>&1 || true; }
restart_panel() { xfce4-panel -r; }
expected_command() { printf '/usr/bin/python3 %s %s %s\n' "$TARGET" render "$1"; }
legacy_command() { printf '%s %s %s\n' "$TARGET" render "$1"; }
verify_installed() {
    local expected type id current_command
    read_ids || return 1
    [[ "$(encode_ids "${ids[@]}")" == "$installed_ids" ]] || return 1
    for id in "${GENMON_IDS[@]}"; do
        type=$(xfconf-query -c "$CHANNEL" -p "$PLUGIN_ROOT$id" 2>/dev/null || true)
        [[ "$type" == genmon ]] || return 1
        expected=$(expected_command "$((id == 4 ? 1 : id - 21))")
        current_command=$(xfconf-query -c "$CHANNEL" -p "$PLUGIN_ROOT$id/command" 2>/dev/null || true)
        [[ "$current_command" == "$expected" || "$current_command" == "$(legacy_command "$((id == 4 ? 1 : id - 21))")" ]] || return 1
    done
}

rollback() {
    [[ -f "$STATE" && ! -L "$STATE" ]] || die 'no hay una instalación del indicador registrada.'
    # This private manifest is written by this installer with mode 0600.
    # shellcheck disable=SC1090
    source "$STATE"
    [[ "${schema:-}" == 1 && "${previous_ids:-}" =~ ^[0-9,]+$ && "${installed_ids:-}" =~ ^[0-9,]+$ && "${script_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'manifiesto del indicador inválido.'
    [[ -f "$TARGET" && ! -L "$TARGET" && "$(hash_file "$TARGET")" == "$script_hash" ]] || die 'el indicador fue editado; no se sobrescribió.'
    read_ids || die 'no se pudo leer la lista actual del panel.'
    [[ "$(encode_ids "${ids[@]}")" == "$installed_ids" ]] || die 'la lista del panel cambió manualmente; no se sobrescribió.'
    decode_ids "$previous_ids"
    OLD_IDS=("${ids[@]}")
    local id expected current_command
    for id in "${GENMON_IDS[@]}"; do
        [[ "$(xfconf-query -c "$CHANNEL" -p "$PLUGIN_ROOT$id" 2>/dev/null || true)" == genmon ]] || die "el plugin $id cambió manualmente; no se sobrescribió."
        expected=$(expected_command "$((id == 4 ? 1 : id - 21))")
        current_command=$(xfconf-query -c "$CHANNEL" -p "$PLUGIN_ROOT$id/command" 2>/dev/null || true)
        [[ "$current_command" == "$expected" || "$current_command" == "$(legacy_command "$((id == 4 ? 1 : id - 21))")" ]] || die "el comando del plugin $id cambió; no se sobrescribió."
    done
    set_ids "${OLD_IDS[@]}"
    xfconf-query -c "$CHANNEL" -p /plugins/plugin-4 -s pager >/dev/null
    for id in "${GENMON_IDS[@]}"; do
        clear_property "$PLUGIN_ROOT$id/command"
        clear_property "$PLUGIN_ROOT$id/use-label"
        clear_property "$PLUGIN_ROOT$id/update-period"
        [[ "$id" == 4 ]] || clear_property "$PLUGIN_ROOT$id"
    done
    rm -f -- "$TARGET" "$STATE"
    rmdir -- "$LOCAL_BIN" 2>/dev/null || true
    restart_panel
    printf '%s\n' 'Se restauró el selector Pager anterior y se retiraron los indicadores SineOS.'
}

case "$ACTION" in
    status)
        if [[ -f "$STATE" ]]; then
            # This private manifest is written by this installer with mode 0600.
            # shellcheck disable=SC1090
            source "$STATE"
            if verify_installed; then printf '%s\n' 'Indicadores de espacios SineOS: activos (número vacío, icono de app abierta).'
            else printf '%s\n' 'Indicadores de espacios SineOS: estado cambiado; se conserva.'; fi
        else
            printf '%s\n' 'Indicadores de espacios SineOS: no instalados.'
        fi
        ;;
    install)
        [[ "${XDG_SESSION_TYPE:-x11}" == x11 ]] || die 'se requiere una sesión XFCE/X11.'
        [[ -f "$SOURCE" && -x /usr/bin/python3 ]] || die 'falta Python 3 o el indicador de espacios.'
        if [[ -f "$STATE" ]]; then
            # This private manifest is written by this installer with mode 0600.
            # shellcheck disable=SC1090
            source "$STATE"
            verify_installed || die 'la instalación existente cambió manualmente; no se sobrescribió.'
            [[ -f "$TARGET" && ! -L "$TARGET" && "$(hash_file "$TARGET")" == "$script_hash" ]] || die 'el indicador instalado cambió manualmente; no se sobrescribió.'
            install -m 0755 "$SOURCE" "$TARGET.new"
            new_script_hash=$(hash_file "$TARGET.new")
            mv -f -- "$TARGET.new" "$TARGET"
            for id in "${GENMON_IDS[@]}"; do
                number=$((id == 4 ? 1 : id - 21))
                set_value "$PLUGIN_ROOT$id/command" string "$(expected_command "$number")"
            done
            printf 'schema=1\nprevious_ids=%q\ninstalled_ids=%q\nscript_hash=%q\n' "$previous_ids" "$installed_ids" "$new_script_hash" > "$STATE.new"
            chmod 600 "$STATE.new"
            mv -f -- "$STATE.new" "$STATE"
            restart_panel
            printf '%s\n' 'Indicadores de espacios actualizados.'
            exit 0
        fi
        [[ ! -e "$TARGET" && ! -L "$TARGET" ]] || die 'ya existe un indicador en la ruta de destino.'
        [[ ! -e "$STATE" && ! -L "$STATE" ]] || die 'ya existe un manifiesto.'
        [[ "$(xfconf-query -c "$CHANNEL" -p "${PLUGIN_ROOT}4" 2>/dev/null || true)" == pager ]] || die 'el elemento 4 ya no es el selector de espacios.'
        for id in 23 24 25; do
            if xfconf-query -c "$CHANNEL" -l | rg -q "^$PLUGIN_ROOT$id(/|$)"; then die "el identificador de plugin $id ya está en uso."; fi
        done
        for property in "$PLUGIN_ROOT"{4,23,24,25}/{command,use-label,update-period}; do
            if xfconf-query -c "$CHANNEL" -p "$property" >/dev/null 2>&1; then die "ya existe configuración previa en $property."; fi
        done
        read_ids || die 'no se pudo leer la lista actual del panel superior.'
        OLD_IDS=("${ids[@]}")
        [[ " ${OLD_IDS[*]} " == *' 4 '* ]] || die 'el selector actual no aparece en el panel superior.'
        for id in 23 24 25; do [[ " ${OLD_IDS[*]} " != *" $id "* ]] || die "el plugin $id ya aparece en el panel."; done
        NEW_IDS=()
        for id in "${OLD_IDS[@]}"; do
            NEW_IDS+=("$id")
            if [[ "$id" == 4 ]]; then NEW_IDS+=(23 24 25); fi
        done
        mkdir -p -- "$LOCAL_BIN" "$STATE_DIR"
        chmod 700 "$STATE_DIR"
        install -m 0755 "$SOURCE" "$TARGET"
        previous_ids=$(encode_ids "${OLD_IDS[@]}")
        installed_ids=$(encode_ids "${NEW_IDS[@]}")
        script_hash=$(hash_file "$TARGET")
        umask 077
        printf 'schema=1\nprevious_ids=%q\ninstalled_ids=%q\nscript_hash=%q\n' "$previous_ids" "$installed_ids" "$script_hash" > "$STATE"
        chmod 600 "$STATE"
        for id in 23 24 25; do set_value "$PLUGIN_ROOT$id" string genmon; done
        for id in "${GENMON_IDS[@]}"; do
            number=$((id == 4 ? 1 : id - 21))
            set_value "$PLUGIN_ROOT$id/command" string "$(expected_command "$number")"
            set_value "$PLUGIN_ROOT$id/use-label" bool false
            set_value "$PLUGIN_ROOT$id/update-period" int 1000
        done
        xfconf-query -c "$CHANNEL" -p "${PLUGIN_ROOT}4" -s genmon >/dev/null
        set_ids "${NEW_IDS[@]}"
        restart_panel
        verify_installed || die 'XFCE no confirmó los cuatro indicadores.'
        printf '%s\n' 'Espacios numerados cuando están vacíos; los espacios ocupados muestran el icono de una app. Cada indicador permite cambiar de espacio. Rollback: bash sineos-workspaces-user.sh rollback'
        ;;
    rollback)
        rollback
        ;;
    *) die 'uso: sineos-workspaces-user.sh {status|install|rollback}' ;;
esac
