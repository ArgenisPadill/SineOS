#!/usr/bin/python3
"""Render or activate one XFCE workspace for the GenMon panel plugin."""

from __future__ import annotations

import html
import hashlib
import os
import sys
from pathlib import Path

import gi

gi.require_version("Wnck", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Wnck


def screen_state():
    screen = Wnck.Screen.get_default()
    if screen is None:
        raise RuntimeError("No se encontró la pantalla X11")
    screen.force_update()
    workspaces = list(screen.get_workspaces())
    if not workspaces:
        raise RuntimeError("XFCE no informó espacios de trabajo")
    return screen, workspaces


def workspace_number(raw: str, count: int) -> int:
    number = int(raw)
    if number < 1 or number > count:
        raise ValueError(f"espacio fuera de rango: {number}")
    return number


def icon_path(number: int, identity: str = "") -> Path:
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR", f"/tmp/sineos-{os.getuid()}"))
    directory = runtime / "sineos-workspace-indicators"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    tag = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:12] if identity else "default"
    return directory / f"workspace-{number}-{tag}.png"


def scaled_icon(window, target: Path) -> bool:
    app = window.get_application()
    pixbuf = app.get_icon() if app is not None else window.get_icon()
    if pixbuf is None:
        return False
    width, height = pixbuf.get_width(), pixbuf.get_height()
    if width < 1 or height < 1:
        return False
    side = 24
    factor = min(side / width, side / height)
    out_width = max(1, round(width * factor))
    out_height = max(1, round(height * factor))
    scaled = pixbuf.scale_simple(out_width, out_height, GdkPixbuf.InterpType.BILINEAR)
    if scaled is None:
        return False
    temp = target.with_suffix(".png.new")
    scaled.savev(str(temp), "png", [], [])
    os.chmod(temp, 0o600)
    os.replace(temp, target)
    return True


def windows_for(screen, number: int):
    result = []
    for window in reversed(screen.get_windows()):
        workspace = window.get_workspace()
        if workspace is None or workspace.get_number() + 1 != number:
            continue
        if window.is_skip_tasklist() or window.is_skip_pager():
            continue
        result.append(window)
    return result


def render(number: int) -> None:
    screen, workspaces = screen_state()
    workspace = workspaces[number - 1]
    windows = windows_for(screen, number)
    active = screen.get_active_workspace() == workspace
    activate = f"{Path(__file__).resolve()} activate {number}"
    activate = html.escape(activate, quote=False)
    if windows:
        window = windows[0]
        app = window.get_application()
        title = (window.get_name() or "Ventana abierta").strip()
        app_name = (app.get_name() if app is not None else "") or title
        target = icon_path(number, f"{window.get_xid()}:{app.get_icon_name() if app else ''}")
        if scaled_icon(window, target):
            output = f"<img>{target}</img><click>{activate}</click>"
        else:
            icon_name = app.get_icon_name() if app is not None else "application-x-executable"
            icon_name = icon_name or "application-x-executable"
            output = f"<icon>{html.escape(icon_name)}</icon><iconclick>{activate}</iconclick>"
        if active:
            output += '<txt><span foreground="#22C7E8">●</span></txt>'
        output += f"<tool>Espacio {number}: {html.escape(app_name)}</tool>"
        print(output)
        return

    color = "#22C7E8" if active else "#E6EDF5"
    edge = "#22C7E8" if active else "#91A3B8"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">
<rect x="1" y="1" width="22" height="22" rx="7" fill="#172638" fill-opacity="0.88" stroke="{edge}" stroke-opacity="0.82" stroke-width="1.4"/>
<text x="12" y="16.5" text-anchor="middle" font-family="Noto Sans, sans-serif" font-size="13" font-weight="700" fill="{color}">{number}</text>
</svg>'''
    target = icon_path(number, "active" if active else "idle")
    svg_temp = target.with_suffix(".svg.new")
    png_temp = target.with_suffix(".png.new")
    svg_temp.write_text(svg, encoding="utf-8")
    os.chmod(svg_temp, 0o600)
    pixbuf = GdkPixbuf.Pixbuf.new_from_file(str(svg_temp))
    pixbuf.savev(str(png_temp), "png", [], [])
    os.chmod(png_temp, 0o600)
    os.replace(png_temp, target)
    svg_temp.unlink(missing_ok=True)
    print(f"<img>{target}</img><click>{activate}</click><tool>Espacio {number}: vacío</tool>")


def activate(number: int) -> None:
    _, workspaces = screen_state()
    workspaces[number - 1].activate(0)


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in {"render", "activate"}:
        print("uso: sineos-workspace-indicator.py {render|activate} N", file=sys.stderr)
        return 2
    try:
        _, workspaces = screen_state()
        number = workspace_number(argv[2], len(workspaces))
        if argv[1] == "render":
            render(number)
        else:
            activate(number)
    except Exception as exc:
        print(f"sineos-workspace-indicator: {exc}", file=sys.stderr)
        if argv[1] == "render":
            print(f"<txt>{html.escape(argv[2])}</txt><tool>Espacio {html.escape(argv[2])}</tool>")
            return 0
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
