#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
SOURCE="$SCRIPT_DIR/docklike/gtk.css"
CONFIG_DIR="$HOME/.config/xfce4-docklike-plugin"
TARGET="$CONFIG_DIR/gtk.css"
STATE_HOME=${XDG_STATE_HOME:-"$HOME/.local/state"}
STATE_DIR="$STATE_HOME/sineos-desktop/docklike"
MANIFEST="$STATE_DIR/manifest"
PANEL_STATE="$STATE_DIR/panel-background"
MAG_STATE="$STATE_DIR/magnification"
TOP_PANEL_STATE="$STATE_DIR/top-panel-glass"
TOP_PANEL_BACKUP="$STATE_DIR/top-panel-glass.before"
DOCK_CONFIG="$HOME/.config/xfce4/panel/docklike-22.rc"
PANEL_PROPERTY=/panels/panel-2/background-style
PANEL_RGBA_PROPERTY=/panels/panel-2/background-rgba
PANEL_SIZE_PROPERTY=/panels/panel-2/size
DOCK_PANEL_SIZE=84
ACTION=${1:-status}

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
hash_file() { sha256sum "$1" | cut -d' ' -f1; }
restart_panel() {
    command -v xfce4-panel >/dev/null 2>&1 || die 'falta xfce4-panel.'
    xfce4-panel -r
}
panel_style() { xfconf-query -c xfce4-panel -p "$PANEL_PROPERTY"; }
panel_size() { xfconf-query -c xfce4-panel -p "$PANEL_SIZE_PROPERTY"; }
panel_rgba() { xfconf-query -c xfce4-panel -p "$PANEL_RGBA_PROPERTY"; }
read_panel_rgba_values() {
    local output line
    output=$(panel_rgba) || return 1
    rgba_values=()
    while IFS= read -r line; do
        line=${line//[[:space:]]/}
        if [[ "$line" =~ ^[0-9]+([.][0-9]+)?$ ]]; then rgba_values+=("$line"); fi
    done <<< "$output"
    [[ ${#rgba_values[@]} -eq 4 ]]
}
valid_rgba() {
    [[ "$1" =~ ^[0-9]+([.][0-9]+)?$ && "$2" =~ ^[0-9]+([.][0-9]+)?$ && "$3" =~ ^[0-9]+([.][0-9]+)?$ && "$4" =~ ^[0-9]+([.][0-9]+)?$ ]]
}
set_panel_rgba() {
    xfconf-query -c xfce4-panel -p "$PANEL_RGBA_PROPERTY" \
        -t double -s "$1" -t double -s "$2" -t double -s "$3" -t double -s "$4"
}
panel_rgba_matches() {
    local expected actual i
    local -a want=("$1" "$2" "$3" "$4") got=()
    read_panel_rgba_values || return 1
    got=("${rgba_values[@]}")
    [[ ${#got[@]} -eq 4 ]] || return 1
    for i in 0 1 2 3; do
        expected=${want[$i]}
        awk -v a="${got[$i]}" -v b="$expected" 'BEGIN { d=a-b; if (d<0) d=-d; exit !(d < 0.000001) }' || return 1
    done
}
apply_magnification() {
    local current_size current_hash new_hash expected_size
    local config_tmp state_tmp
    if [[ -f "$MAG_STATE" && ! -L "$MAG_STATE" ]]; then
        # This private file is written by this installer with mode 0600.
        # shellcheck disable=SC1090
        source "$MAG_STATE"
        [[ "${schema:-}" == 1 && "${previous_size:-}" =~ ^[0-9]+$ && "${config_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'estado de ampliación inválido.'
        [[ -z "${managed_size:-}" || "$managed_size" == 72 || "$managed_size" == "$DOCK_PANEL_SIZE" ]] || die 'tamaño gestionado inválido.'
        current_size=$(panel_size)
        expected_size=${managed_size:-72}
        [[ -f "$DOCK_CONFIG" && ! -L "$DOCK_CONFIG" && "$(hash_file "$DOCK_CONFIG")" == "$config_hash" && "$current_size" == "$expected_size" ]] || die 'la configuración de ampliación cambió manualmente; se conserva.'
        current_hash=$(hash_file "$DOCK_CONFIG")
        config_tmp="$DOCK_CONFIG.new"
        state_tmp="$MAG_STATE.new"
        cat > "$config_tmp" <<'EOF'
[user]
forceIconSize=true
iconSize=54
EOF
        new_hash=$(hash_file "$config_tmp")
        if [[ "$new_hash" != "$current_hash" ]]; then
            mv -f -- "$config_tmp" "$DOCK_CONFIG"
            printf 'schema=1\nprevious_size=%q\nmanaged_size=%q\nconfig_hash=%q\n' "$previous_size" "$DOCK_PANEL_SIZE" "$new_hash" > "$state_tmp"
            chmod 600 "$state_tmp"
            mv -f -- "$state_tmp" "$MAG_STATE"
        else
            rm -f -- "$config_tmp"
        fi
        if [[ "$current_size" != "$DOCK_PANEL_SIZE" ]]; then
            xfconf-query -c xfce4-panel -p "$PANEL_SIZE_PROPERTY" -s "$DOCK_PANEL_SIZE" || die 'no se pudo ampliar el panel para dar espacio al hover.'
            [[ "$(panel_size)" == "$DOCK_PANEL_SIZE" ]] || die 'XFCE no confirmó el espacio para la ampliación.'
        fi
        umask 077
        printf 'schema=1\nprevious_size=%q\nmanaged_size=%q\nconfig_hash=%q\n' "$previous_size" "$DOCK_PANEL_SIZE" "$(hash_file "$DOCK_CONFIG")" > "$MAG_STATE.new"
        chmod 600 "$MAG_STATE.new"
        mv -f -- "$MAG_STATE.new" "$MAG_STATE"
        return 0
    fi
    current_size=$(panel_size) || die 'no se pudo leer el tamaño actual del panel.'
    [[ "$current_size" =~ ^[0-9]+$ ]] || die 'tamaño actual del panel inválido.'
    [[ ! -e "$DOCK_CONFIG" && ! -L "$DOCK_CONFIG" ]] || die 'ya existe configuración de Docklike; no se sobrescribe.'
    umask 077
    cat > "$DOCK_CONFIG" <<'EOF'
[user]
forceIconSize=true
iconSize=54
EOF
    config_hash=$(hash_file "$DOCK_CONFIG")
    printf 'schema=1\nprevious_size=%q\nmanaged_size=%q\nconfig_hash=%q\n' "$current_size" "$DOCK_PANEL_SIZE" "$config_hash" > "$MAG_STATE"
    chmod 600 "$DOCK_CONFIG" "$MAG_STATE"
    if ! xfconf-query -c xfce4-panel -p "$PANEL_SIZE_PROPERTY" -s "$DOCK_PANEL_SIZE" || [[ "$(panel_size 2>/dev/null || true)" != "$DOCK_PANEL_SIZE" ]]; then
        xfconf-query -c xfce4-panel -p "$PANEL_SIZE_PROPERTY" -s "$current_size" >/dev/null 2>&1 || true
        rm -f -- "$DOCK_CONFIG" "$MAG_STATE"
        die 'XFCE no confirmó el tamaño de panel; se restauró el tamaño anterior.'
    fi
}
rollback_magnification() {
    local current_size expected_size
    [[ -f "$MAG_STATE" && ! -L "$MAG_STATE" ]] || die 'no hay ampliación de Docklike registrada.'
    # This private file is written by this installer with mode 0600.
    # shellcheck disable=SC1090
    source "$MAG_STATE"
    [[ "${schema:-}" == 1 && "${previous_size:-}" =~ ^[0-9]+$ && "${config_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'estado de ampliación inválido.'
    [[ -z "${managed_size:-}" || "$managed_size" == 72 || "$managed_size" == "$DOCK_PANEL_SIZE" ]] || die 'tamaño gestionado inválido.'
    expected_size=${managed_size:-72}
    current_size=$(panel_size)
    [[ -f "$DOCK_CONFIG" && ! -L "$DOCK_CONFIG" && "$(hash_file "$DOCK_CONFIG")" == "$config_hash" && "$current_size" == "$expected_size" ]] || die 'la configuración o el tamaño del panel cambió manualmente; no se sobrescribió.'
    xfconf-query -c xfce4-panel -p "$PANEL_SIZE_PROPERTY" -s "$previous_size"
    [[ "$(panel_size)" == "$previous_size" ]] || die 'XFCE no confirmó el tamaño anterior.'
    rm -f -- "$DOCK_CONFIG" "$MAG_STATE"
    restart_panel
    printf '%s\n' 'Se restauró el tamaño previo del panel y se retiró la ampliación de Docklike.'
}
refresh_managed_css() {
    [[ -f "$MANIFEST" && ! -L "$MANIFEST" && -f "$TARGET" && ! -L "$TARGET" ]] || die 'faltan los archivos gestionados de Docklike.'
    # This private file is written by this installer with mode 0600.
    # shellcheck disable=SC1090
    source "$MANIFEST"
    [[ "${schema:-}" == 1 && "${css_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'manifiesto de Docklike inválido.'
    [[ "$(hash_file "$TARGET")" == "$css_hash" ]] || die 'el CSS de Docklike fue editado; se conserva.'
    local new_hash
    new_hash=$(hash_file "$SOURCE")
    [[ "$new_hash" != "$css_hash" ]] || return 0
    install -m 0644 "$SOURCE" "$TARGET.new"
    mv -f -- "$TARGET.new" "$TARGET"
    umask 077
    printf 'schema=1\ncss_hash=%q\n' "$new_hash" > "$MANIFEST.new"
    chmod 600 "$MANIFEST.new"
    mv -f -- "$MANIFEST.new" "$MANIFEST"
}
read_panel_state() {
    [[ -f "$PANEL_STATE" && ! -L "$PANEL_STATE" ]] || die 'no hay un cambio de fondo de panel registrado.'
    # This private file is written by this script with mode 0600.
    # shellcheck disable=SC1090
    source "$PANEL_STATE"
    [[ "${schema:-}" == 2 && "${previous_style:-}" =~ ^[0-9]+$ ]] || die 'estado de fondo de panel inválido.'
    valid_rgba "${previous_r:-x}" "${previous_g:-x}" "${previous_b:-x}" "${previous_a:-x}" || die 'color previo del panel inválido.'
}
rollback_panel_background() {
    read_panel_state
    read_panel_rgba_values || die 'XFCE no devolvió cuatro valores numéricos de color.'
    [[ "$(panel_style)" == 1 && "${rgba_values[3]:-x}" =~ ^0([.]0+)?$ ]] || die 'el fondo actual cambió; se conserva para no sobrescribir un ajuste manual.'
    set_panel_rgba "$previous_r" "$previous_g" "$previous_b" "$previous_a"
    xfconf-query -c xfce4-panel -p "$PANEL_PROPERTY" -s "$previous_style"
    [[ "$(panel_style)" == "$previous_style" ]] && panel_rgba_matches "$previous_r" "$previous_g" "$previous_b" "$previous_a" || die 'XFCE no confirmó la restauración del fondo.'
    rm -f -- "$PANEL_STATE"
    restart_panel
    printf '%s\n' 'Se restauró el fondo anterior del panel inferior.'
}
apply_top_panel_glass() {
    local previous_hash new_hash previous_manifest_hash
    [[ -f "$MANIFEST" && ! -L "$MANIFEST" && -f "$TARGET" && ! -L "$TARGET" && -f "$SOURCE" ]] || die 'falta la instalación gestionada de Docklike.'
    # This private file is written by this installer with mode 0600.
    # shellcheck disable=SC1090
    source "$MANIFEST"
    [[ "${schema:-}" == 1 && "${css_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'manifiesto de Docklike inválido.'
    [[ "$(hash_file "$TARGET")" == "$css_hash" ]] || die 'el CSS de Docklike cambió manualmente; se conserva.'
    if [[ -f "$TOP_PANEL_STATE" ]]; then
        [[ ! -L "$TOP_PANEL_STATE" && -f "$TOP_PANEL_BACKUP" && ! -L "$TOP_PANEL_BACKUP" ]] || die 'estado de cristal superior incompleto.'
        # This private file is written by this installer with mode 0600.
        # shellcheck disable=SC1090
        source "$TOP_PANEL_STATE"
        [[ "${schema:-}" == 1 && "${previous_hash:-}" =~ ^[0-9a-f]{64}$ && "${managed_hash:-}" == "$css_hash" && "$(hash_file "$TOP_PANEL_BACKUP")" == "$previous_hash" ]] || die 'el estilo glass del panel superior cambió; se conserva.'
    else
        [[ ! -e "$TOP_PANEL_BACKUP" && ! -L "$TOP_PANEL_BACKUP" ]] || die 'ya existe una copia previa del panel superior.'
        previous_hash=$css_hash
        install -m 0600 "$TARGET" "$TOP_PANEL_BACKUP"
    fi
    refresh_managed_css
    new_hash=$(hash_file "$TARGET")
    umask 077
    printf 'schema=1\nprevious_hash=%q\nmanaged_hash=%q\n' "$previous_hash" "$new_hash" > "$TOP_PANEL_STATE.new"
    chmod 600 "$TOP_PANEL_STATE.new"
    mv -f -- "$TOP_PANEL_STATE.new" "$TOP_PANEL_STATE"
    restart_panel
    printf '%s\n' 'Efecto glass aplicado solo al panel superior; el inferior conserva su estilo aprobado. Rollback: bash sineos-docklike-user.sh rollback-top-glass'
}
rollback_top_panel_glass() {
    [[ -f "$TOP_PANEL_STATE" && ! -L "$TOP_PANEL_STATE" && -f "$TOP_PANEL_BACKUP" && ! -L "$TOP_PANEL_BACKUP" ]] || die 'no hay un cambio glass del panel superior registrado.'
    # This private file is written by this installer with mode 0600.
    # shellcheck disable=SC1090
    source "$TOP_PANEL_STATE"
    [[ "${schema:-}" == 1 && "${previous_hash:-}" =~ ^[0-9a-f]{64}$ && "${managed_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'estado glass del panel superior inválido.'
    [[ -f "$MANIFEST" && ! -L "$MANIFEST" && -f "$TARGET" && ! -L "$TARGET" && "$(hash_file "$TOP_PANEL_BACKUP")" == "$previous_hash" && "$(hash_file "$TARGET")" == "$managed_hash" ]] || die 'el CSS cambió después de aplicar el cristal; no se sobrescribió.'
    install -m 0644 "$TOP_PANEL_BACKUP" "$TARGET.rollback"
    mv -f -- "$TARGET.rollback" "$TARGET"
    umask 077
    printf 'schema=1\ncss_hash=%q\n' "$previous_hash" > "$MANIFEST.new"
    chmod 600 "$MANIFEST.new"
    mv -f -- "$MANIFEST.new" "$MANIFEST"
    rm -f -- "$TOP_PANEL_BACKUP" "$TOP_PANEL_STATE"
    restart_panel
    printf '%s\n' 'Se restauró el CSS anterior del panel superior; el diseño inferior sigue activo.'
}

case "$ACTION" in
    status)
        if [[ -f "$MANIFEST" && -f "$TARGET" ]]; then
            printf '%s\n' 'Estilo SineOS de Docklike instalado.'
        elif [[ -e "$TARGET" ]]; then
            printf '%s\n' 'Docklike tiene CSS propio; no está gestionado por SineOS.'
        else
            printf '%s\n' 'Estilo SineOS de Docklike no instalado.'
        fi
        if [[ -f "$PANEL_STATE" ]]; then printf '%s\n' 'Fondo del panel inferior: transparente (color sólido con alfa cero; reversible).'
        else printf 'Fondo del panel inferior: %s\n' "$(panel_style 2>/dev/null || printf desconocido)"; fi
        if [[ -f "$MAG_STATE" ]]; then printf '%s\n' 'Ampliación de Docklike al pasar el cursor: activa (reversible).'; fi
        if [[ -f "$TOP_PANEL_STATE" ]]; then printf '%s\n' 'Efecto glass del panel superior: activo (reversible).'; fi
        ;;
    install)
        [[ "${XDG_SESSION_TYPE:-x11}" == x11 ]] || die 'se requiere una sesión XFCE/X11.'
        [[ -f "$SOURCE" ]] || die 'falta el CSS de origen.'
        [[ ! -e "$TARGET" && ! -e "$MANIFEST" ]] || die 'ya existe un CSS o manifiesto; no se sobrescribe.'
        mkdir -p -- "$CONFIG_DIR" "$STATE_DIR"
        chmod 700 "$STATE_DIR"
        install -m 0644 "$SOURCE" "$TARGET"
        umask 077
        printf 'schema=1\ncss_hash=%q\n' "$(hash_file "$TARGET")" > "$MANIFEST"
        chmod 600 "$MANIFEST"
        if ! restart_panel; then
            rm -f -- "$TARGET" "$MANIFEST"
            die 'no se pudo reiniciar xfce4-panel; el CSS se retiró.'
        fi
        printf '%s\n' 'Estilo de botones de Docklike instalado. Para quitar también el fondo negro del panel, usa: bash sineos-docklike-user.sh transparent'
        ;;
    transparent)
        [[ "${XDG_SESSION_TYPE:-x11}" == x11 ]] || die 'se requiere una sesión XFCE/X11.'
        [[ -f "$MANIFEST" && -f "$TARGET" ]] || die 'instala primero el estilo SineOS de Docklike.'
        [[ -f "$SOURCE" ]] || die 'falta el CSS actualizado de Docklike.'
        refresh_managed_css
        current=$(panel_style) || die 'no se pudo leer el fondo del panel XFCE.'
        [[ "$current" =~ ^[0-9]+$ ]] || die 'valor de fondo XFCE inesperado.'
        read_panel_rgba_values || die 'XFCE no devolvió cuatro valores numéricos de color.'
        valid_rgba "${rgba_values[0]}" "${rgba_values[1]}" "${rgba_values[2]}" "${rgba_values[3]}" || die 'el color actual del panel no es válido.'
        previous_style=$current
        previous_r=${rgba_values[0]}; previous_g=${rgba_values[1]}; previous_b=${rgba_values[2]}; previous_a=${rgba_values[3]}
        if [[ -e "$PANEL_STATE" ]]; then
            [[ ! -L "$PANEL_STATE" ]] || die 'el estado del panel es un enlace simbólico.'
            # Migrate the earlier style-only record, which left the RGBA value untouched.
            # shellcheck disable=SC1090
            source "$PANEL_STATE"
            if [[ "${schema:-}" == 2 ]]; then
                [[ "$current" == 1 && "${rgba_values[3]}" =~ ^0([.]0+)?$ ]] || die 'el fondo cambió manualmente; se conserva.'
                apply_magnification
                restart_panel
                printf '%s\n' 'CSS actualizado: la cápsula glass responde con más recorrido y brillo; accesos y ventanas crecen al pasar el cursor. Se conservan los iconos.'
                exit 0
            fi
            [[ "${schema:-}" == 1 && "${previous_style:-}" =~ ^[0-9]+$ ]] || die 'el fondo ya está gestionado; usa status o rollback-background.'
        fi
        [[ ! ( "$current" == 1 && "${rgba_values[3]}" =~ ^0([.]0+)?$ ) ]] || { printf '%s\n' 'El fondo del panel ya es transparente.'; exit 0; }
        mkdir -p -- "$STATE_DIR"
        chmod 700 "$STATE_DIR"
        umask 077
        printf 'schema=2\nprevious_style=%q\nprevious_r=%q\nprevious_g=%q\nprevious_b=%q\nprevious_a=%q\n' \
            "$previous_style" "$previous_r" "$previous_g" "$previous_b" "$previous_a" > "$PANEL_STATE"
        chmod 600 "$PANEL_STATE"
        if ! set_panel_rgba "$previous_r" "$previous_g" "$previous_b" 0 || ! xfconf-query -c xfce4-panel -p "$PANEL_PROPERTY" -s 1 || [[ "$(panel_style 2>/dev/null || true)" != 1 ]] || ! panel_rgba_matches "$previous_r" "$previous_g" "$previous_b" 0; then
            set_panel_rgba "$previous_r" "$previous_g" "$previous_b" "$previous_a" >/dev/null 2>&1 || true
            xfconf-query -c xfce4-panel -p "$PANEL_PROPERTY" -s "$previous_style" >/dev/null 2>&1 || true
            rm -f -- "$PANEL_STATE"
            die 'XFCE no confirmó el color transparente; se restauró el valor anterior.'
        fi
        if ! restart_panel; then
            set_panel_rgba "$previous_r" "$previous_g" "$previous_b" "$previous_a" >/dev/null 2>&1 || true
            xfconf-query -c xfce4-panel -p "$PANEL_PROPERTY" -s "$previous_style" >/dev/null 2>&1 || true
            rm -f -- "$PANEL_STATE"
            die 'no se pudo reiniciar xfce4-panel; se restauró el fondo anterior.'
        fi
        apply_magnification
        restart_panel
        printf '%s\n' 'Panel glass ampliado a 84 px para dejar espacio al hover; accesos y ventanas crecen de 54 a 76 px y reciben un brillo más visible. Los iconos se conservan. Rollback: bash sineos-docklike-user.sh rollback-magnification'
        ;;
    top-glass)
        [[ "${XDG_SESSION_TYPE:-x11}" == x11 ]] || die 'se requiere una sesión XFCE/X11.'
        apply_top_panel_glass
        ;;
    rollback-top-glass)
        rollback_top_panel_glass
        ;;
    rollback-background)
        rollback_panel_background
        ;;
    rollback-magnification)
        rollback_magnification
        ;;
    uninstall)
        [[ -f "$MANIFEST" && ! -L "$MANIFEST" ]] || die 'no hay instalación registrada.'
        # This private file is created by this installer with mode 0600.
        # shellcheck disable=SC1090
        source "$MANIFEST"
        [[ "${schema:-}" == 1 && "${css_hash:-}" =~ ^[0-9a-f]{64}$ ]] || die 'manifiesto inválido.'
        [[ -f "$TARGET" && ! -L "$TARGET" && "$(hash_file "$TARGET")" == "$css_hash" ]] || die 'el CSS fue editado o ya no coincide; se conserva.'
        if [[ -f "$TOP_PANEL_STATE" ]]; then rollback_top_panel_glass; fi
        if [[ -f "$MAG_STATE" ]]; then rollback_magnification; fi
        if [[ -f "$PANEL_STATE" ]]; then rollback_panel_background; fi
        rm -f -- "$TARGET" "$MANIFEST"
        rmdir -- "$CONFIG_DIR" 2>/dev/null || true
        restart_panel
        printf '%s\n' 'Se retiró el estilo SineOS de Docklike y se restauró el aspecto del tema GTK.'
        ;;
    *) die 'uso: sineos-docklike-user.sh {status|install|transparent|top-glass|rollback-top-glass|rollback-magnification|rollback-background|uninstall}' ;;
esac
