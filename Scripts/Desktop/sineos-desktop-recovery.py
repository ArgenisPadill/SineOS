#!/usr/bin/env python3
"""SineOS Desktop Experience Alpha 0.1: local pre-SDE recovery checkpoint."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pwd
import grp
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path


VERSION = "0.1.0-alpha"
SCHEMA_VERSION = 1
SECRET_ASSIGNMENT = re.compile(
    rb"(?im)^\s*(?:password|passwd|secret|token|api[_-]?key|"
    rb"private[_-]?key|client[_-]?secret|authorization)\s*[:=]\s*"
    rb"(?:[^\s\"']|\"[^\"]+\"|'[^']+')+"
)
SECRET_FILENAME = re.compile(
    r"(?i)^(?:\.env(?:\..*)?|credentials?(?:\..*)?|"
    r"id_(?:rsa|ed25519)|.*(?:\.key|\.p12|\.pfx))$"
)
REQUIRED_COMPONENTS = {"xfce", "lightdm"}


class RecoveryError(RuntimeError):
    pass


def require_isolated_root(root: Path, operation: str) -> Path:
    root = root.expanduser().resolve()
    temp_root = Path(tempfile.gettempdir()).resolve()
    if root == temp_root or not root.is_relative_to(temp_root):
        host_parent = host_validation_parent().resolve()
        if root == host_parent or not root.is_relative_to(host_parent):
            raise RecoveryError(f"{operation} bloqueado: el root debe estar en {temp_root} o en la zona autorizada de prueba del usuario.")
    marker = root / ".sineos-isolated-test-root"
    allowed_markers = {"SDE Alpha 0.1 isolated ownership test"}
    host_parent = host_validation_parent().resolve()
    if root != host_parent and root.is_relative_to(host_parent):
        allowed_markers.add("SDE Alpha 0.1 authorized host recovery test")
    if not marker.is_file() or marker.read_text(encoding="utf-8").strip() not in allowed_markers:
        raise RecoveryError(f"{operation} bloqueado: falta la marca de destino aislado.")
    return root


def require_temp_path(path: Path, label: str) -> Path:
    path = path.expanduser().absolute().resolve()
    temp_root = Path(tempfile.gettempdir()).resolve()
    host_parent = host_validation_parent().resolve()
    if ((path == temp_root or not path.is_relative_to(temp_root))
            and (path == host_parent or not path.is_relative_to(host_parent))):
        raise RecoveryError(f"{label} bloqueado: solo se admiten rutas dentro de {temp_root}.")
    return path


def host_validation_parent() -> Path:
    return home_dir() / ".local/state/sineos-desktop/recovery/host-validation"


def home_dir() -> Path:
    sudo_uid = os.environ.get("SUDO_UID")
    if sudo_uid and os.geteuid() == 0:
        try:
            return Path(pwd.getpwuid(int(sudo_uid)).pw_dir)
        except (KeyError, ValueError):
            pass
    return Path.home()


def state_dir() -> Path:
    configured = os.environ.get("XDG_STATE_HOME")
    return Path(configured).expanduser() if configured else home_dir() / ".local/state"


def default_backup() -> Path:
    return state_dir() / "sineos-desktop/recovery/pre-sde"


def command_output(command: list[str]) -> str | None:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=8, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def package_version(package: str) -> str | None:
    value = command_output([
        "dpkg-query", "-W", "-f=${Version} ${Status}", package,
    ])
    if not value or not value.endswith("install ok installed"):
        return None
    return value.removesuffix(" install ok installed")


def os_metadata() -> dict:
    result = {"pretty_name": None, "debian_version": None}
    os_release = Path("/etc/os-release")
    if os_release.is_file():
        for line in os_release.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("PRETTY_NAME="):
                result["pretty_name"] = line.partition("=")[2].strip().strip('"')
    debian_version = Path("/etc/debian_version")
    if debian_version.is_file():
        result["debian_version"] = debian_version.read_text(encoding="utf-8", errors="replace").strip()
    return result


def metadata(path: Path) -> dict:
    info = path.lstat()
    try:
        owner = pwd.getpwuid(info.st_uid).pw_name
    except KeyError:
        owner = str(info.st_uid)
    try:
        group = grp.getgrgid(info.st_gid).gr_name
    except KeyError:
        group = str(info.st_gid)
    return {
        "mode": stat.S_IMODE(info.st_mode),
        "uid": info.st_uid,
        "gid": info.st_gid,
        "owner": owner,
        "group": group,
    }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write_bytes(path: Path, data: bytes, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def atomic_write_json(path: Path, value: dict, mode: int = 0o600) -> None:
    atomic_write_bytes(path, (json.dumps(value, indent=2) + "\n").encode("utf-8"), mode)


def atomic_copy_file(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent)
    os.close(fd)
    temporary = Path(temporary_name)
    try:
        shutil.copy2(source, temporary, follow_symlinks=False)
        os.replace(temporary, destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def wallpaper_sources(xfce_config: Path) -> list[Path]:
    xml_path = xfce_config / "xfconf/xfce-perchannel-xml/xfce4-desktop.xml"
    if not xml_path.is_file():
        return []
    try:
        root = ET.parse(xml_path).getroot()
    except (OSError, ET.ParseError):
        return []
    found = set()
    for element in root.iter("property"):
        if element.attrib.get("name") not in {"last-image", "last-single-image"}:
            continue
        raw = element.attrib.get("value", "").strip()
        if not raw:
            continue
        candidate = Path(raw).expanduser()
        try:
            candidate.resolve().relative_to(home_dir().resolve())
        except (OSError, ValueError):
            continue
        if candidate.is_file():
            found.add(candidate)
    return sorted(found, key=lambda item: str(item))


def source_specs() -> list[dict]:
    home = home_dir()
    xfce = home / ".config/xfce4"
    specs = [
        {"name": "xfce", "source": xfce, "backup_path": "xfce", "required": True, "restore_method": "copy", "priority": 20},
        {"name": "lightdm", "source": Path("/etc/lightdm"), "backup_path": "lightdm", "required": True, "restore_method": "privileged-copy", "priority": 10},
        {"name": "picom-user", "source": home / ".config/picom", "backup_path": "picom/user", "required": False, "restore_method": "copy", "priority": 40},
        {"name": "picom-system", "source": Path("/etc/xdg/picom"), "backup_path": "picom/system", "required": False, "restore_method": "privileged-copy", "priority": 40},
        {"name": "picom-system-file", "source": Path("/etc/picom.conf"), "backup_path": "picom/picom.conf", "required": False, "restore_method": "privileged-copy", "priority": 40},
        {"name": "tlp-main", "source": Path("/etc/tlp.conf"), "backup_path": "tlp/tlp.conf", "required": False, "restore_method": "privileged-copy", "priority": 30},
        {"name": "tlp-dropins", "source": Path("/etc/tlp.d"), "backup_path": "tlp/tlp.d", "required": False, "restore_method": "privileged-copy", "priority": 30},
        {"name": "tlp-defaults", "source": Path("/etc/default/tlp"), "backup_path": "tlp/default-tlp", "required": False, "restore_method": "privileged-copy", "priority": 30},
        {"name": "autostart-user", "source": home / ".config/autostart", "backup_path": "autostart/user", "required": False, "restore_method": "copy", "priority": 20},
        {"name": "autostart-system", "source": Path("/etc/xdg/autostart"), "backup_path": "autostart/system", "required": False, "restore_method": "privileged-copy", "priority": 20},
        {"name": "displays", "source": xfce / "xfconf/xfce-perchannel-xml/displays.xml", "backup_path": "displays/xfce4-displays.xml", "required": False, "restore_method": "copy", "priority": 25},
        {"name": "associations", "source": home / ".config/mimeapps.list", "backup_path": "associations/mimeapps.list", "required": False, "restore_method": "copy", "priority": 20},
        {"name": "gtk3", "source": home / ".config/gtk-3.0", "backup_path": "gtk/gtk-3.0", "required": False, "restore_method": "copy", "priority": 40},
    ]
    for index, wallpaper in enumerate(wallpaper_sources(xfce), start=1):
        specs.append({
            "name": f"wallpaper-{index}",
            "source": wallpaper,
            "backup_path": f"wallpapers/{index:02d}-{wallpaper.name}",
            "required": False,
            "restore_method": "copy",
            "priority": 40,
        })
    return specs


def copy_entry(source: Path, destination: Path, component: dict, entries: list[dict]) -> None:
    info = source.lstat()
    common = {
        "component": component["name"],
        "source": str(source),
        "backup_path": destination.as_posix(),
        "restore_method": component["restore_method"],
        "priority": component["priority"],
        "required": component["required"],
        **metadata(source),
    }

    if stat.S_ISLNK(info.st_mode):
        destination.parent.mkdir(parents=True, exist_ok=True)
        target = os.readlink(source)
        os.symlink(target, destination)
        entries.append({**common, "type": "symlink", "target": target})
        return

    if stat.S_ISDIR(info.st_mode):
        destination.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(destination, stat.S_IMODE(info.st_mode) & 0o700 or 0o700)
        entries.append({**common, "type": "directory"})
        for child in sorted(source.iterdir(), key=lambda item: item.name):
            if "\n" in child.name or "\r" in child.name:
                raise RecoveryError(f"Nombre de archivo no admitido en {component['name']}.")
            if child.is_file() and SECRET_FILENAME.fullmatch(child.name):
                raise RecoveryError(
                    f"Se detectó un archivo potencialmente secreto en {component['name']}; "
                    "no se copió ningún dato. Revisión local necesaria."
                )
            if child.is_file() and not child.is_symlink():
                try:
                    with child.open("rb") as stream:
                        sample = stream.read(2 * 1024 * 1024)
                    if b"\0" not in sample and SECRET_ASSIGNMENT.search(sample):
                        raise RecoveryError(
                            f"Se detectó una posible credencial en {component['name']}; "
                            "no se copió ningún dato. Revisión local necesaria."
                        )
                except (OSError, PermissionError) as exc:
                    raise RecoveryError(f"No se pudo revisar {component['name']} por secretos.") from exc
            copy_entry(child, destination / child.name, component, entries)
        return

    if not stat.S_ISREG(info.st_mode):
        raise RecoveryError(f"Tipo de archivo especial no admitido: componente {component['name']}.")
    try:
        with source.open("rb") as stream:
            sample = stream.read(2 * 1024 * 1024)
    except OSError as exc:
        raise RecoveryError(f"No se pudo leer un archivo de {component['name']}.") from exc
    if b"\0" not in sample and SECRET_ASSIGNMENT.search(sample):
        raise RecoveryError(
            f"Se detectó una posible credencial en {component['name']}; "
            "no se copió ningún dato. Revisión local necesaria."
        )
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    shutil.copy2(source, destination, follow_symlinks=False)
    entries.append({**common, "type": "file", "sha256": sha256_file(destination)})


def host_manifest() -> dict:
    packages = (
        "xfce4-session", "xfce4-panel", "lightdm", "picom", "tlp",
        "arc-theme", "papirus-icon-theme", "fonts-noto-core", "fonts-jetbrains-mono",
    )
    return {
        "hostname": os.uname().nodename,
        "os": os_metadata(),
        "kernel": os.uname().release,
        "packages": {name: package_version(name) for name in packages},
    }


def backup_create(target: Path) -> None:
    target = target.expanduser().absolute()
    if target.exists() or target.is_symlink():
        raise RecoveryError(f"El respaldo ya existe y no se sobrescribe: {target}")
    xfce = home_dir() / ".config/xfce4"
    if not xfce.is_dir():
        raise RecoveryError("No existe ~/.config/xfce4; no se creó ningún respaldo.")
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if target == default_backup():
        os.chmod(target.parent, 0o700)
    elif stat.S_IMODE(target.parent.stat().st_mode) & 0o077:
        raise RecoveryError("El directorio padre del respaldo personalizado debe tener permisos 0700.")
    staging = target.parent / f".{target.name}.creating-{os.getpid()}"
    if staging.exists():
        raise RecoveryError("Existe un respaldo temporal anterior; revisar antes de continuar.")
    staging.mkdir(mode=0o700)
    os.chmod(staging, 0o700)
    entries: list[dict] = []
    components = []
    try:
        for spec in source_specs():
            source = spec["source"]
            if not source.exists() and not source.is_symlink():
                components.append({**{k: v for k, v in spec.items() if k != "source"}, "source": str(source), "status": "absent"})
                if spec["required"]:
                    raise RecoveryError(f"Falta el componente obligatorio: {spec['name']}.")
                continue
            try:
                copy_entry(source, staging / Path(spec["backup_path"]), spec, entries)
            except PermissionError as exc:
                raise RecoveryError(f"Sin permiso para respaldar el componente {spec['name']}.") from exc
            components.append({**{k: v for k, v in spec.items() if k != "source"}, "source": str(source), "status": "copied"})

        for entry in entries:
            entry["backup_path"] = Path(entry["backup_path"]).relative_to(staging).as_posix()
        checksum_lines = []
        for entry in entries:
            if entry["type"] == "file":
                checksum_lines.append(f"{entry['sha256']}  {entry['backup_path']}")
        (staging / "checksums.sha256").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
        (staging / "checksums.sha256").chmod(0o600)

        manifest = {
            "schema_version": SCHEMA_VERSION,
            "tool_version": VERSION,
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "backup_path": str(target),
            "host": host_manifest(),
            "components": components,
            "entries": entries,
            "notes": [
                "Copia local pre-SDE; no contiene contraseñas, tokens ni llaves privadas.",
                "No se aplicaron cambios al escritorio durante la creación del respaldo.",
            ],
        }
        (staging / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (staging / "manifest.json").chmod(0o600)
        component_rows = "\n".join(f"- {item['name']}: {item['status']}" for item in components)
        readme = (
            "# Respaldo local previo a SDE\n\n"
            f"Creado: {manifest['created_at']}\n\n"
            "Validación: ejecutar `sineos-desktop-recovery.py verify`.\n"
            "Simulación: ejecutar `sineos-desktop-recovery.py restore pre-sde --dry-run`.\n"
            "Este respaldo no sustituye el backup externo de SineOS.\n\n"
            "Componentes:\n" + component_rows + "\n"
        )
        (staging / "README.md").write_text(readme, encoding="utf-8")
        (staging / "README.md").chmod(0o600)
        os.rename(staging, target)
        os.chmod(target, 0o700)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    print(f"Respaldo creado: {target}")
    print("Estado: pendiente de verify y restore dry-run.")


def read_manifest(backup: Path) -> dict:
    path = backup / "manifest.json"
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecoveryError("manifest.json no existe o no es válido.") from exc
    if manifest.get("schema_version") != SCHEMA_VERSION:
        raise RecoveryError("Versión de manifest.json no compatible.")
    return manifest


def verify_backup(backup: Path) -> dict:
    backup = backup.expanduser().absolute()
    if not backup.is_dir() or backup.is_symlink():
        raise RecoveryError("No existe un directorio de respaldo válido.")
    if stat.S_IMODE(backup.stat().st_mode) != 0o700:
        raise RecoveryError("El directorio raíz del respaldo debe tener permisos 0700.")
    if not (backup / "README.md").is_file():
        raise RecoveryError("README.md no existe en el respaldo.")
    manifest = read_manifest(backup)
    failures = []
    checked = 0
    expected_files = {}
    seen_paths = set()
    for entry in manifest.get("entries", []):
        relative = Path(entry.get("backup_path", ""))
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            failures.append("el manifiesto contiene una ruta de respaldo insegura")
            continue
        if relative.as_posix() in seen_paths:
            failures.append("el manifiesto contiene rutas de respaldo duplicadas")
            continue
        seen_paths.add(relative.as_posix())
        if not all(isinstance(entry.get(field), int) for field in ("mode", "uid", "gid")):
            failures.append(f"metadatos de propiedad incompletos: {entry.get('backup_path', '?')}")
            continue
        if not entry.get("restore_method") or not isinstance(entry.get("priority"), int):
            failures.append(f"método u orden de restauración incompleto: {entry.get('backup_path', '?')}")
            continue
        path = backup / relative
        kind = entry.get("type")
        try:
            if kind == "file":
                if not path.is_file() or path.is_symlink():
                    raise RecoveryError("falta o no es archivo regular")
                actual = sha256_file(path)
                if actual != entry.get("sha256"):
                    raise RecoveryError("SHA-256 no coincide")
                expected_files[entry["backup_path"]] = actual
                checked += 1
            elif kind == "directory":
                if not path.is_dir() or path.is_symlink():
                    raise RecoveryError("falta el directorio")
            elif kind == "symlink":
                if not path.is_symlink() or os.readlink(path) != entry.get("target"):
                    raise RecoveryError("el enlace simbólico no coincide")
                checked += 1
            else:
                raise RecoveryError("tipo no reconocido en el manifiesto")
        except (OSError, RecoveryError) as exc:
            failures.append(f"{entry.get('backup_path', '?')}: {exc}")

    checksum_file = backup / "checksums.sha256"
    listed = {}
    try:
        for line in checksum_file.read_text(encoding="utf-8").splitlines():
            if not line:
                continue
            digest, separator, name = line.partition("  ")
            if not separator or not re.fullmatch(r"[0-9a-f]{64}", digest):
                failures.append("checksums.sha256 tiene una línea inválida")
                continue
            listed[name] = digest
    except OSError:
        failures.append("checksums.sha256 no existe o no se puede leer")
    if listed != expected_files:
        failures.append("checksums.sha256 no coincide con los archivos del manifiesto")

    for filename in ("README.md", "manifest.json", "checksums.sha256"):
        item = backup / filename
        try:
            if stat.S_IMODE(item.stat().st_mode) != 0o600:
                failures.append(f"{filename} debe tener permisos 0600")
        except OSError:
            failures.append(f"{filename} no existe o no se puede inspeccionar")

    required = [component for component in manifest.get("components", []) if component.get("required")]
    if any(component.get("status") != "copied" for component in required):
        failures.append("falta un componente obligatorio")
    component_state = {component.get("name"): component.get("status") for component in manifest.get("components", [])}
    if any(component_state.get(name) != "copied" for name in REQUIRED_COMPONENTS):
        failures.append("el manifiesto no contiene todos los componentes pre-SDE obligatorios")
    if failures:
        raise RecoveryError("Verificación fallida:\n- " + "\n- ".join(failures))
    result = {"backup": str(backup), "files_and_links_checked": checked, "components": len(manifest.get("components", []))}
    print(f"PASS: SHA-256 y estructura válidos ({checked} archivos/enlaces).");
    return result


def current_digest(path: Path) -> str | None:
    if path.is_symlink():
        return "symlink:" + os.readlink(path)
    if path.is_file():
        return sha256_file(path)
    return None


def ownership_rollback(root: Path, ledger_path: Path, operation: str = "rollback") -> dict:
    """Apply the ownership rules only inside an explicitly supplied isolated root."""
    root = require_isolated_root(root, "Rollback")
    ledger_path = require_temp_path(ledger_path, "Ledger")
    try:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecoveryError("ownership.json no se puede leer o no contiene JSON válido.") from exc
    if ledger.get("schema_version") != 1 or not isinstance(ledger.get("entries"), list):
        raise RecoveryError("ownership.json tiene un esquema inválido.")
    completed, conflicts, observed = [], [], []
    seen_paths = set()
    for item in ledger["entries"]:
        required = ("component", "path", "owner_type", "previous_hash", "applied_hash", "restore_method", "sde_version", "schema_version")
        if not isinstance(item, dict) or item.get("schema_version") != 1 or any(k not in item for k in required) or not all(item.get(k) for k in
                ("component", "path", "owner_type", "restore_method", "sde_version")):
            raise RecoveryError("Entrada de ownership incompleta.")
        kind = item["owner_type"]
        if kind not in {"owned", "managed-block", "observed"}:
            raise RecoveryError("Tipo de propiedad desconocido.")
        if item.get("severity", "minor") not in {"minor", "important", "critical"}:
            raise RecoveryError("Severidad de conflicto desconocida.")
        normalized_path = Path(item["path"]).as_posix()
        if normalized_path in seen_paths:
            raise RecoveryError("ownership.json contiene rutas duplicadas.")
        seen_paths.add(normalized_path)
        for hash_field in ("previous_hash", "applied_hash"):
            value = item[hash_field]
            if value is not None and (not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value)):
                raise RecoveryError(f"Hash inválido en {item['path']}.")
        if kind == "observed":
            observed.append(item["path"])
            continue
        relative = Path(item["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise RecoveryError("Ruta de ownership fuera del root aislado.")
        destination = root / relative
        resolved_destination = destination.resolve()
        if root not in resolved_destination.parents:
            raise RecoveryError("Ruta de ownership fuera del root aislado.")
        if destination.is_dir() and not destination.is_symlink():
            raise RecoveryError(f"Rollback Alpha 0.1 solo admite entradas de archivo: {item['path']}")
        expected = item.get("applied_hash")
        current = current_digest(destination) if destination.exists() or destination.is_symlink() else None
        if kind == "managed-block" and destination.is_file() and not destination.is_symlink():
            raw = destination.read_bytes()
            begin = item.get("begin_marker", "# BEGIN SINEOS MANAGED BLOCK").encode()
            end = item.get("end_marker", "# END SINEOS MANAGED BLOCK").encode()
            start, finish = raw.find(begin), raw.find(end)
            if start >= 0 and finish >= start:
                finish += len(end)
                current = hashlib.sha256(raw[start:finish]).hexdigest()
        if current == item.get("previous_hash"):
            completed.append(item["path"])
            continue
        if current != expected:
            conflict_dir = root / ".sineos-conflicts"
            if conflict_dir.is_symlink() or (conflict_dir.exists() and not conflict_dir.is_dir()):
                raise RecoveryError("El directorio de snapshots de conflicto no es seguro.")
            conflict_dir.mkdir(mode=0o700, exist_ok=True)
            path_key = hashlib.sha256(item["path"].encode()).hexdigest()[:16]
            content_key = current.split(":", 1)[-1] if current and current.startswith("symlink:") else (current or "missing")
            snapshot = conflict_dir / f"{path_key}-{hashlib.sha256(content_key.encode()).hexdigest()[:12]}.current"
            if snapshot.is_symlink():
                raise RecoveryError("El destino del snapshot de conflicto es un enlace simbólico.")
            if destination.is_file() and not destination.is_symlink():
                if not snapshot.exists():
                    atomic_copy_file(destination, snapshot)
            elif destination.is_symlink():
                if not snapshot.exists():
                    atomic_write_bytes(snapshot, ("symlink:" + os.readlink(destination)).encode("utf-8"))
            elif destination.is_dir():
                if not snapshot.exists():
                    shutil.copytree(destination, snapshot)
            conflicts.append({"path": item["path"], "severity": item.get("severity", "minor"),
                              "snapshot": str(snapshot.relative_to(root)) if snapshot.exists() else None,
                              "current_hash": current})
            item["conflict"] = conflicts[-1]
            if item.get("severity") in {"important", "critical"}:
                break
            continue
        prior = item.get("previous_copy")
        if kind == "owned":
            if prior:
                source = (ledger_path.parent / prior).resolve()
                if not source.is_file() or sha256_file(source) != item.get("previous_hash"):
                    raise RecoveryError(f"Copia previa ausente o inválida: {item['path']}")
                atomic_copy_file(source, destination)
            else:
                destination.unlink(missing_ok=True)
        else:
            # managed-block hashes refer to bytes between explicit SDE markers.
            content = destination.read_bytes()
            begin, end = item.get("begin_marker", "# BEGIN SINEOS MANAGED BLOCK").encode(), item.get("end_marker", "# END SINEOS MANAGED BLOCK").encode()
            start, finish = content.find(begin), content.find(end)
            if start < 0 or finish < start:
                raise RecoveryError(f"Marcadores managed-block inválidos: {item['path']}")
            finish += len(end)
            block = content[start:finish]
            if hashlib.sha256(block).hexdigest() != expected:
                raise RecoveryError(f"Hash managed-block inconsistente: {item['path']}")
            previous_source = (ledger_path.parent / prior).resolve() if prior else None
            previous_block = previous_source.read_bytes() if previous_source else b""
            prefix = content[:start]
            if not previous_block and item.get("managed_added_separator") and prefix.endswith(b"\n"):
                prefix = prefix[:-1]
            atomic_write_bytes(destination, prefix + previous_block + content[finish:],
                                stat.S_IMODE(destination.stat().st_mode))
        completed.append(item["path"])
    if any(c["severity"] == "critical" for c in conflicts):
        status = "stopped_critical"
    elif any(c["severity"] == "important" for c in conflicts):
        status = "stopped_important_needs_validation"
    else:
        status = "complete"
    ledger["rollback"] = {"operation": operation, "completed": completed,
                          "conflicts": conflicts, "observed": observed, "status": status}
    atomic_write_json(ledger_path, ledger)
    return ledger["rollback"]


def ownership_uninstall(root: Path, ledger_path: Path) -> dict:
    """Uninstall follows the same ownership-safe restoration rules as rollback."""
    return ownership_rollback(root, ledger_path, operation="uninstall")


def ownership_record(root: Path, ledger_path: Path, component: str, relative_path: str,
                     owner_type: str, restore_method: str, previous_copy: Path | None,
                     severity: str, previous_absent: bool = False,
                     managed_added_separator: bool = False) -> dict:
    """Record a post-apply state for an isolated ownership test root."""
    root = require_isolated_root(root, "Registro")
    ledger_path = require_temp_path(ledger_path, "Ledger")
    relative = Path(relative_path)
    destination = root / relative
    if relative.is_absolute() or ".." in relative.parts or root not in destination.resolve().parents:
        raise RecoveryError("La ruta debe permanecer dentro del root aislado.")
    if owner_type not in {"owned", "managed-block", "observed"} or severity not in {"minor", "important", "critical"}:
        raise RecoveryError("Tipo de propiedad o severidad inválida.")
    if not component or not restore_method:
        raise RecoveryError("component y restore-method son obligatorios.")
    if destination.is_dir() and not destination.is_symlink():
        raise RecoveryError("Alpha 0.1 solo registra archivos y enlaces, no directorios.")
    if not destination.exists() and not destination.is_symlink():
        raise RecoveryError("El recurso aplicado debe existir al registrarlo.")
    if previous_absent and previous_copy:
        raise RecoveryError("previous-absent y previous-copy son excluyentes.")
    if owner_type == "owned" and not previous_absent and not previous_copy:
        raise RecoveryError("Para owned indique --previous-absent o una --previous-copy.")
    if owner_type == "managed-block" and not previous_copy:
        raise RecoveryError("managed-block requiere --previous-copy (puede ser un archivo vacío).")
    if owner_type == "observed" and (previous_absent or previous_copy):
        raise RecoveryError("observed no admite snapshot previo.")
    previous_path = previous_copy.expanduser().resolve() if previous_copy else None
    previous_hash = None
    if previous_path:
        previous_path = require_temp_path(previous_path, "Copia previa")
        if not previous_path.is_file() or previous_path.is_symlink():
            raise RecoveryError("previous-copy debe ser una copia regular de archivo.")
        previous_hash = sha256_file(previous_path)
        ledger_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not previous_path.is_relative_to(ledger_path.parent.resolve()):
            saved_previous = ledger_path.parent / "previous" / (hashlib.sha256(relative.as_posix().encode()).hexdigest()[:16] + ".bin")
            saved_previous.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            if not saved_previous.exists() and not saved_previous.is_symlink():
                atomic_copy_file(previous_path, saved_previous)
            elif sha256_file(saved_previous) != previous_hash:
                raise RecoveryError("La copia previa existente no coincide; no se reemplazó.")
            previous_path = saved_previous
    ledger_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    applied_hash = current_digest(destination) if destination.exists() or destination.is_symlink() else None
    if owner_type == "observed":
        previous_hash = applied_hash
    begin, end = b"# BEGIN SINEOS MANAGED BLOCK", b"# END SINEOS MANAGED BLOCK"
    if owner_type == "managed-block":
        if not destination.is_file() or destination.is_symlink():
            raise RecoveryError("managed-block requiere un archivo regular existente.")
        raw = destination.read_bytes(); start, finish = raw.find(begin), raw.find(end)
        if start < 0 or finish < start:
            raise RecoveryError("No se encontraron marcadores managed-block válidos.")
        finish += len(end)
        applied_hash = hashlib.sha256(raw[start:finish]).hexdigest()
        if previous_path:
            previous_bytes = previous_path.read_bytes()
            if previous_bytes and (not previous_bytes.startswith(begin) or not previous_bytes.rstrip().endswith(end)):
                raise RecoveryError("previous-copy de managed-block debe contener solamente el bloque administrado.")
            previous_hash = hashlib.sha256(previous_bytes).hexdigest() if previous_bytes else None
    if applied_hash is None and owner_type != "owned":
        raise RecoveryError("No se puede registrar un recurso observado o managed-block ausente.")
    entry = {"component": component, "path": relative.as_posix(), "owner_type": owner_type,
             "previous_hash": previous_hash, "applied_hash": applied_hash,
             "restore_method": restore_method, "sde_version": VERSION,
             "schema_version": 1, "severity": severity}
    if previous_path:
        try:
            entry["previous_copy"] = previous_path.relative_to(ledger_path.parent.resolve()).as_posix()
        except ValueError as exc:
            raise RecoveryError("No se pudo guardar previous-copy junto al ledger.") from exc
    if owner_type == "managed-block":
        entry["begin_marker"] = begin.decode(); entry["end_marker"] = end.decode()
        entry["managed_added_separator"] = managed_added_separator
    ledger = {"schema_version": 1, "entries": []}
    if ledger_path.exists():
        try:
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise RecoveryError("ownership.json existente no es JSON válido.") from exc
        if ledger.get("schema_version") != 1 or not isinstance(ledger.get("entries"), list):
            raise RecoveryError("ownership.json existente tiene esquema inválido.")
    existing = next((item for item in ledger["entries"] if item.get("path") == entry["path"]), None)
    if existing:
        if existing == entry:
            return existing
        raise RecoveryError("La ruta ya está registrada con otro estado; no se sobrescribió el baseline.")
    ledger["entries"].append(entry)
    temporary = ledger_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    os.chmod(temporary, 0o600)
    os.replace(temporary, ledger_path)
    return entry


def ownership_apply(root: Path, ledger_path: Path, component: str, relative_path: str,
                    owner_type: str, restore_method: str, source: Path | None,
                    severity: str) -> dict:
    """Apply one test change, save its previous state, and register ownership atomically enough for Alpha."""
    root = require_isolated_root(root, "Aplicación")
    ledger_path = require_temp_path(ledger_path, "Ledger")
    relative = Path(relative_path)
    destination = root / relative
    if relative.is_absolute() or ".." in relative.parts or root not in destination.resolve().parents:
        raise RecoveryError("La ruta debe permanecer dentro del root aislado.")
    if owner_type not in {"owned", "managed-block", "observed"}:
        raise RecoveryError("Tipo de propiedad inválido.")
    if owner_type == "observed":
        if source:
            raise RecoveryError("observed no se aplica; retire --source.")
        return ownership_record(root, ledger_path, component, relative_path, owner_type,
                                restore_method, None, severity)
    if not source:
        raise RecoveryError("owned y managed-block requieren --source.")
    source = source.expanduser().resolve()
    source = require_temp_path(source, "Archivo de origen")
    if not source.is_file() or source.is_symlink():
        raise RecoveryError("--source debe ser un archivo regular.")
    if destination.is_symlink() or (destination.exists() and not destination.is_file()):
        raise RecoveryError("El destino debe estar ausente o ser un archivo regular.")
    if ledger_path.exists():
        existing = json.loads(ledger_path.read_text(encoding="utf-8"))
        if any(item.get("path") == relative.as_posix() for item in existing.get("entries", [])):
            raise RecoveryError("La ruta ya pertenece al ledger; no se modifica el baseline existente.")
    ledger_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    previous_copy = None
    previous_absent = not destination.exists()
    previous_bytes = None
    managed_block = None
    added_separator = False
    if owner_type == "managed-block":
        begin, end = b"# BEGIN SINEOS MANAGED BLOCK", b"# END SINEOS MANAGED BLOCK"
        new_block = source.read_bytes()
        start_new, finish_new = new_block.find(begin), new_block.find(end)
        if start_new != 0 or finish_new < start_new or new_block[finish_new + len(end):].strip():
            raise RecoveryError("--source debe contener exactamente un bloque SDE delimitado.")
        managed_block = new_block
        if not destination.is_file():
            raise RecoveryError("managed-block requiere que el archivo compartido ya exista.")
        content = destination.read_bytes()
        start, finish = content.find(begin), content.find(end)
        if start >= 0:
            if finish < start or content.find(begin, start + len(begin)) >= 0 or content.find(end, finish + len(end)) >= 0:
                raise RecoveryError("El bloque actual tiene marcadores ambiguos.")
            finish += len(end)
            previous_bytes = content[start:finish]
            applied_content = content[:start] + managed_block + content[finish:]
        else:
            if end in content or b"# BEGIN SINEOS MANAGED BLOCK" in content:
                raise RecoveryError("Marcador managed-block incompleto.")
            previous_bytes = b""
            added_separator = bool(content and not content.endswith(b"\n"))
            applied_content = content + (b"\n" if added_separator else b"") + managed_block
    else:
        applied_content = source.read_bytes()
        if destination.exists():
            previous_bytes = destination.read_bytes()
    if previous_bytes is not None:
        previous_dir = ledger_path.parent / "previous"
        previous_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        previous_copy = previous_dir / (hashlib.sha256(relative.as_posix().encode()).hexdigest()[:16] + ".bin")
        if previous_copy.exists():
            raise RecoveryError("Ya existe una copia previa para esta ruta; se preserva sin sobrescribir.")
        if previous_copy.exists() or previous_copy.is_symlink():
            raise RecoveryError("La copia previa para esta ruta ya existe; no se sobrescribe.")
        atomic_write_bytes(previous_copy, previous_bytes, 0o600)
    destination.parent.mkdir(parents=True, exist_ok=True)
    old_mode = stat.S_IMODE(destination.stat().st_mode) if destination.exists() else 0o600
    try:
        atomic_write_bytes(destination, applied_content, old_mode)
        result = ownership_record(root, ledger_path, component, relative_path, owner_type,
                                  restore_method, previous_copy, severity, previous_absent,
                                  added_separator)
        return result
    except Exception:
        if previous_bytes is None:
            destination.unlink(missing_ok=True)
        else:
            atomic_write_bytes(destination, previous_bytes if owner_type == "owned" else (
                content[:start] + previous_bytes + content[finish:] if start >= 0 else content
            ), old_mode)
        if previous_copy:
            previous_copy.unlink(missing_ok=True)
        raise


def ownership_check(root: Path, ledger_path: Path) -> dict:
    """Read-only comparison of an isolated root against its ownership ledger."""
    root = require_isolated_root(root, "Inspección")
    ledger_path = require_temp_path(ledger_path, "Ledger")
    try:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecoveryError("ownership.json no se puede leer o no contiene JSON válido.") from exc
    if ledger.get("schema_version") != 1 or not isinstance(ledger.get("entries"), list):
        raise RecoveryError("ownership.json tiene un esquema inválido.")
    results, seen = [], set()
    for item in ledger["entries"]:
        if not isinstance(item, dict) or item.get("schema_version") != 1 or any(
                key not in item for key in ("path", "owner_type", "previous_hash", "applied_hash")):
            raise RecoveryError("Entrada ownership inválida.")
        path = item.get("path")
        relative = Path(path) if isinstance(path, str) else Path("/")
        if relative.is_absolute() or ".." in relative.parts or relative.as_posix() in seen:
            raise RecoveryError("Ruta absoluta, traversal o duplicada en ownership.json.")
        seen.add(relative.as_posix())
        destination = root / relative
        if root not in destination.resolve().parents:
            raise RecoveryError("Ruta de ownership fuera del root aislado.")
        kind = item.get("owner_type")
        if kind not in {"owned", "managed-block", "observed"}:
            raise RecoveryError("Tipo de propiedad desconocido.")
        severity = item.get("severity", "minor")
        if severity not in {"minor", "important", "critical"}:
            raise RecoveryError("Severidad de conflicto desconocida.")
        current = current_digest(destination) if destination.exists() or destination.is_symlink() else None
        if kind == "managed-block":
            current = None
            if destination.is_file() and not destination.is_symlink():
                raw = destination.read_bytes()
                begin = item.get("begin_marker", "# BEGIN SINEOS MANAGED BLOCK").encode()
                end = item.get("end_marker", "# END SINEOS MANAGED BLOCK").encode()
                start, finish = raw.find(begin), raw.find(end)
                if start >= 0 and finish >= start:
                    finish += len(end)
                    current = hashlib.sha256(raw[start:finish]).hexdigest()
        expected = item.get("applied_hash")
        if kind == "observed":
            state = "observed_changed" if current != expected else "observed_unchanged"
        elif current == expected:
            state = "applied_unchanged"
        elif current == item.get("previous_hash"):
            state = "previous_state"
        else:
            state = "conflict"
        results.append({"path": relative.as_posix(), "owner_type": kind, "state": state,
                        "severity": severity, "current_hash": current})
    conflicts = [item for item in results if item["state"] == "conflict"]
    critical = sum(1 for item in conflicts if item["severity"] == "critical")
    important = sum(1 for item in conflicts if item["severity"] == "important")
    return {"status": "conflicts_found" if conflicts else "clean", "entries": results,
            "conflict_count": len(conflicts), "important_conflicts": important,
            "critical_conflicts": critical}


def ownership_host_smoke() -> dict:
    """Exercise ownership recovery on disposable files under the user's private state directory."""
    parent = host_validation_parent()
    if parent.resolve() != parent or not parent.is_relative_to(home_dir().resolve()):
        raise RecoveryError("La zona de prueba del usuario contiene enlaces o sale de su directorio personal.")
    parent_created = not parent.exists()
    parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if parent.is_symlink() or not parent.is_dir():
        raise RecoveryError("La zona de prueba del usuario no es un directorio seguro.")
    root = Path(tempfile.mkdtemp(prefix="host-smoke-", dir=parent))
    os.chmod(root, 0o700)
    (root / ".sineos-isolated-test-root").write_text(
        "SDE Alpha 0.1 authorized host recovery test", encoding="utf-8"
    )
    ledger = root / "state/ownership.json"
    cases = []
    try:
        existing = root / "existing.conf"
        existing.write_text("baseline-user-state", encoding="utf-8")
        source = root / "applied-source"
        source.write_text("temporary-sde-state", encoding="utf-8")
        ownership_apply(root, ledger, "host-smoke", "existing.conf", "owned", "copy", source, "minor")
        if ownership_check(root, ledger)["status"] != "clean":
            raise RecoveryError("El estado recién aplicado no se validó.")
        ownership_rollback(root, ledger)
        if existing.read_text(encoding="utf-8") != "baseline-user-state":
            raise RecoveryError("No se recuperó el baseline de prueba del usuario.")
        cases.append("existing-file-restored")

        new_source = root / "new-source"
        new_source.write_text("temporary-created-file", encoding="utf-8")
        ownership_apply(root, ledger, "host-smoke", "created.conf", "owned", "delete", new_source, "minor")
        ownership_rollback(root, ledger)
        if (root / "created.conf").exists():
            raise RecoveryError("El rollback no retiró el archivo temporal creado por SDE.")
        cases.append("created-file-removed")

        (root / "observed.conf").write_text("observed-user-state", encoding="utf-8")
        ownership_record(root, ledger, "host-smoke", "observed.conf", "observed", "none", None, "minor")
        ownership_uninstall(root, ledger)
        if (root / "observed.conf").read_text(encoding="utf-8") != "observed-user-state":
            raise RecoveryError("Uninstall alteró un recurso observado.")
        cases.append("observed-preserved")

        conflict_source = root / "conflict-source"
        conflict_source.write_text("temporary-owned-state", encoding="utf-8")
        (root / "conflict.conf").write_text("conflict-baseline", encoding="utf-8")
        ownership_apply(root, ledger, "host-smoke", "conflict.conf", "owned", "copy", conflict_source, "minor")
        (root / "conflict.conf").write_text("manual-user-edit", encoding="utf-8")
        report = ownership_rollback(root, ledger)
        if (root / "conflict.conf").read_text(encoding="utf-8") != "manual-user-edit":
            raise RecoveryError("El conflicto manual fue sobrescrito.")
        if report["status"] != "complete" or not report["conflicts"]:
            raise RecoveryError("El conflicto manual no quedó registrado correctamente.")
        saved_conflict = root / report["conflicts"][0]["snapshot"]
        if not saved_conflict.is_file() or sha256_file(saved_conflict) != sha256_file(root / "conflict.conf"):
            raise RecoveryError("La copia previa al conflicto no coincide con el estado manual.")
        cases.append("manual-conflict-preserved-and-snapshotted")
    except Exception:
        print(f"Prueba fallida; estado temporal conservado en {root}", file=sys.stderr)
        raise
    else:
        shutil.rmtree(root)
        if parent_created:
            parent.rmdir()
    return {"status": "PASS", "scope": "user-state scratch files only", "cases": cases,
            "cleaned": True}


def wallpaper_checkpoint_paths() -> tuple[Path, Path, Path]:
    home = home_dir().resolve()
    checkpoint_dir = home / ".local/state/sineos-desktop/checkpoints/alpha-0.1-wallpaper-01"
    target = home / ".local/share/sineos-desktop/wallpapers/sineos-sde-alpha-01.svg"
    asset = Path(__file__).resolve().with_name("sineos-sde-wallpaper-alpha-01.svg")
    return checkpoint_dir, target, asset


def wallpaper_record() -> tuple[dict, Path, Path, Path]:
    checkpoint_dir, target, asset = wallpaper_checkpoint_paths()
    home = home_dir().resolve()
    record_path = checkpoint_dir / "rollback.json"
    if checkpoint_dir.is_symlink() or not record_path.is_file() or record_path.is_symlink():
        raise RecoveryError("No existe un checkpoint SDE válido para el fondo Alpha 0.1.")
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecoveryError("El checkpoint del fondo no contiene JSON válido.") from exc
    expected_property = "/backdrop/screen0/monitoreDP-1/workspace0/last-image"
    if (record.get("xfconf_channel") != "xfce4-desktop"
            or record.get("xfconf_property") != expected_property
            or record.get("applied_value") != str(target)
            or not record.get("previous_value")):
        raise RecoveryError("Checkpoint de fondo no coincide con el incremento autorizado.")
    previous_backup = checkpoint_dir / record.get("previous_backup", "")
    previous_path = Path(record["previous_value"])
    if (not previous_path.is_relative_to(home)
            or not previous_backup.is_file() or previous_backup.is_symlink()
            or sha256_file(previous_backup) != record.get("previous_sha256")):
        raise RecoveryError("Checkpoint previo del fondo no pasa validación SHA-256.")
    return record, record_path, target, asset


def xfconf_get(channel: str, prop: str) -> str:
    result = subprocess.run(["xfconf-query", "-c", channel, "-p", prop],
                            capture_output=True, text=True, check=False)
    if result.returncode:
        raise RecoveryError("No se pudo leer el valor XFConf de wallpaper.")
    return result.stdout.strip()


def xfconf_set_wallpaper(channel: str, prop: str, value: str) -> None:
    result = subprocess.run(["xfconf-query", "-c", channel, "-p", prop, "-s", value],
                            capture_output=True, text=True, check=False)
    if result.returncode or xfconf_get(channel, prop) != value:
        raise RecoveryError("XFConf no confirmó el valor de wallpaper solicitado.")
    reload_result = subprocess.run(["xfdesktop", "--reload"], capture_output=True, text=True, check=False)
    if reload_result.returncode:
        raise RecoveryError("XFCE no confirmó la recarga del fondo.")


def wallpaper_apply() -> dict:
    record, record_path, target, asset = wallpaper_record()
    channel, prop = record["xfconf_channel"], record["xfconf_property"]
    current = xfconf_get(channel, prop)
    if record.get("applied") and current == str(target):
        if target.is_symlink() or not target.is_file() or sha256_file(target) != record.get("applied_sha256"):
            raise RecoveryError("El asset configurado cambió; no se declaró el wallpaper aplicado.")
        return {"status": "already_applied", "display": "eDP-1"}
    if current != record["previous_value"]:
        raise RecoveryError("XFConf cambió desde el checkpoint; se conserva el estado actual.")
    if not asset.is_file() or sha256_file(asset) != record.get("applied_sha256"):
        raise RecoveryError("El asset SDE no coincide con el hash del checkpoint.")
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
    if target.is_symlink() or (target.exists() and sha256_file(target) != record["applied_sha256"]):
        raise RecoveryError("El destino del wallpaper existe con contenido no reconocido.")
    if not target.exists():
        atomic_copy_file(asset, target)
    try:
        xfconf_set_wallpaper(channel, prop, str(target))
        record["applied"] = True
        atomic_write_json(record_path, record)
    except Exception:
        try:
            xfconf_set_wallpaper(channel, prop, record["previous_value"])
        finally:
            target.unlink(missing_ok=True)
        raise
    return {"status": "applied", "display": "eDP-1", "asset_sha256": record["applied_sha256"]}


def wallpaper_rollback() -> dict:
    record, record_path, target, _asset = wallpaper_record()
    channel, prop = record["xfconf_channel"], record["xfconf_property"]
    current = xfconf_get(channel, prop)
    if current == record["previous_value"] and not target.exists():
        return {"status": "already_rolled_back", "display": "eDP-1"}
    if current != str(target):
        raise RecoveryError("El fondo actual fue cambiado manualmente; no se sobrescribió.")
    if not target.is_file() or target.is_symlink() or sha256_file(target) != record.get("applied_sha256"):
        raise RecoveryError("El asset SDE cambió; se preservó sin revertir.")
    previous_path = Path(record["previous_value"])
    previous_backup = record_path.parent / record["previous_backup"]
    if not previous_path.is_relative_to(home_dir().resolve()):
        raise RecoveryError("La ruta previa del fondo sale del directorio del usuario.")
    if not previous_backup.is_file() or sha256_file(previous_backup) != record.get("previous_sha256"):
        raise RecoveryError("El respaldo del fondo previo no pasa SHA-256.")
    if previous_path.exists():
        if previous_path.is_symlink() or sha256_file(previous_path) != record["previous_sha256"]:
            raise RecoveryError("El fondo previo cambió; no se sobrescribió.")
    else:
        atomic_copy_file(previous_backup, previous_path)
    xfconf_set_wallpaper(channel, prop, record["previous_value"])
    if xfconf_get(channel, prop) != record["previous_value"]:
        raise RecoveryError("XFConf no confirmó la reversión del fondo.")
    target.unlink()
    record["applied"] = False
    record["rollback_tested"] = True
    atomic_write_json(record_path, record)
    return {"status": "rolled_back", "display": "eDP-1", "rollback_tested": True}


def wallpaper_status() -> dict:
    record, _record_path, target, _asset = wallpaper_record()
    current = xfconf_get(record["xfconf_channel"], record["xfconf_property"])
    if current == str(target):
        if target.is_symlink() or not target.is_file() or sha256_file(target) != record.get("applied_sha256"):
            state = "asset_conflict"
        else:
            state = "applied"
    else:
        state = "baseline" if current == record["previous_value"] else "manual_change"
    return {"status": state, "display": "eDP-1", "checkpoint_valid": True}


def cursor_checkpoint_path() -> Path:
    return home_dir() / ".local/state/sineos-desktop/checkpoints/alpha-0.1-cursor-01/rollback.json"


def cursor_read() -> tuple[bool, str | None]:
    result = subprocess.run(["xfconf-query", "-c", "xsettings", "-p", "/Gtk/CursorThemeName"],
                            capture_output=True, text=True, check=False)
    if result.returncode == 0:
        return True, result.stdout.strip()
    return False, None


def cursor_set(value: str | None) -> tuple[bool, str | None]:
    present, _current = cursor_read()
    if value is None:
        if present:
            result = subprocess.run(["xfconf-query", "-c", "xsettings", "-p", "/Gtk/CursorThemeName", "-r"],
                                    capture_output=True, text=True, check=False)
            if result.returncode:
                raise RecoveryError("No se pudo restablecer el cursor XFConf previo.")
    else:
        command = ["xfconf-query", "-c", "xsettings", "-p", "/Gtk/CursorThemeName"]
        if present:
            command += ["-s", value]
        else:
            command += ["-n", "-t", "string", "-s", value]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        if result.returncode:
            raise RecoveryError("No se pudo actualizar el tema de cursor XFConf.")
    return cursor_read()


def cursor_apply() -> dict:
    checkpoint = cursor_checkpoint_path()
    theme_index = Path("/usr/share/icons/breeze_cursors/index.theme")
    if not theme_index.is_file() or "Name=Breeze\n" not in theme_index.read_text(encoding="utf-8", errors="replace"):
        raise RecoveryError("El tema Breeze no está instalado en el sistema.")
    if checkpoint.is_symlink():
        raise RecoveryError("El checkpoint del cursor es un enlace simbólico.")
    if checkpoint.exists():
        try:
            record = json.loads(checkpoint.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RecoveryError("El checkpoint del cursor no es válido.") from exc
        if record.get("property") != "/Gtk/CursorThemeName" or record.get("target") != "Breeze":
            raise RecoveryError("El checkpoint no corresponde al incremento de cursor autorizado.")
    else:
        present, previous = cursor_read()
        checkpoint.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        record = {"property": "/Gtk/CursorThemeName", "previous_present": present,
                  "previous_value": previous, "target": "Breeze", "applied": False,
                  "rollback_tested": False}
        atomic_write_json(checkpoint, record)
    current_present, current = cursor_read()
    if record.get("applied") and current_present and current == "Breeze":
        return {"status": "already_applied", "theme": "Breeze"}
    if current_present != record.get("previous_present") or current != record.get("previous_value"):
        raise RecoveryError("El cursor XFConf cambió desde el checkpoint; se preserva el estado actual.")
    cursor_set("Breeze")
    present, value = cursor_read()
    if not present or value != "Breeze":
        cursor_set(record["previous_value"] if record["previous_present"] else None)
        raise RecoveryError("XFConf no confirmó Breeze; se restauró el valor previo.")
    record["applied"] = True
    atomic_write_json(checkpoint, record)
    return {"status": "applied", "theme": "Breeze", "rollback_checkpoint": str(checkpoint)}


def cursor_rollback() -> dict:
    checkpoint = cursor_checkpoint_path()
    if not checkpoint.is_file() or checkpoint.is_symlink():
        raise RecoveryError("No existe un checkpoint válido del cursor.")
    try:
        record = json.loads(checkpoint.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecoveryError("El checkpoint del cursor no es válido.") from exc
    present, value = cursor_read()
    if present == record.get("previous_present") and value == record.get("previous_value"):
        return {"status": "already_rolled_back", "rollback_tested": record.get("rollback_tested", False)}
    if not present or value != record.get("target"):
        raise RecoveryError("El cursor actual fue cambiado manualmente; no se sobrescribió.")
    restored_present, restored_value = cursor_set(
        record["previous_value"] if record.get("previous_present") else None
    )
    if restored_present != record.get("previous_present") or restored_value != record.get("previous_value"):
        cursor_set("Breeze")
        raise RecoveryError("XFConf no confirmó la reversión del cursor.")
    record["applied"] = False
    record["rollback_tested"] = True
    atomic_write_json(checkpoint, record)
    return {"status": "rolled_back", "rollback_tested": True}


def cursor_status() -> dict:
    present, value = cursor_read()
    checkpoint = cursor_checkpoint_path()
    if not checkpoint.is_file():
        return {"status": "unmanaged", "present": present, "value": value}
    record = json.loads(checkpoint.read_text(encoding="utf-8"))
    status = "applied" if present and value == record.get("target") else (
        "baseline" if present == record.get("previous_present") and value == record.get("previous_value")
        else "manual_change"
    )
    return {"status": status, "present": present, "value": value,
            "rollback_tested": record.get("rollback_tested", False)}


PANEL_ACCENT_BLOCK = b"""/* BEGIN SINEOS SDE ALPHA 0.1 PANEL ACCENT */
@define-color sineos_accent #3B82F6;
@define-color sineos_accent_cyan #22C7E8;
@define-color sineos_text_primary #E6EDF5;

.xfce4-panel #xfce-panel-button:hover,
.xfce4-panel #xfce-panel-toggle-button:hover,
.xfce4-panel #whiskermenu-button:hover,
.xfce4-panel #applicationmenu-button:hover,
.xfce4-panel #actions-button:hover,
.xfce4-panel #clock-button:hover,
.xfce4-panel #pulseaudio-button:hover,
.xfce4-panel #sn-button:hover {
  background-color: alpha(@sineos_accent, 0.20);
  color: @sineos_text_primary;
}

.xfce4-panel #xfce-panel-toggle-button:checked,
.xfce4-panel #whiskermenu-button:checked,
.xfce4-panel .tasklist .toggle:checked {
  background-color: alpha(@sineos_accent, 0.28);
  color: @sineos_text_primary;
}

entry selection,
textview text selection,
treeview.view:selected,
iconview.view:selected {
  background-color: @sineos_accent;
  color: @sineos_text_primary;
}

button.suggested-action {
  background-image: none;
  background-color: @sineos_accent;
  color: @sineos_text_primary;
}

button.suggested-action:hover {
  background-color: #2563EB;
}

button.suggested-action:focus {
  outline-color: @sineos_accent_cyan;
}
/* END SINEOS SDE ALPHA 0.1 PANEL ACCENT */"""


def panel_css_paths() -> tuple[Path, Path, Path]:
    home = home_dir().resolve()
    css = home / ".config/gtk-3.0/gtk.css"
    checkpoint_dir = home / ".local/state/sineos-desktop/checkpoints/alpha-0.1-panel-accent-01"
    return css, checkpoint_dir, checkpoint_dir / "previous-gtk.css"


def panel_restart() -> None:
    subprocess.run(["xfce4-panel", "--quit"], capture_output=True, text=True, check=False, timeout=8)
    for _ in range(10):
        result = subprocess.run(["pgrep", "-x", "xfce4-panel"], capture_output=True, text=True, check=False)
        if result.returncode != 0:
            break
        time.sleep(0.2)
    else:
        raise RecoveryError("El panel no terminó; no se iniciará una segunda instancia.")
    try:
        subprocess.Popen(["xfce4-panel"], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    except OSError as exc:
        raise RecoveryError("No se pudo iniciar xfce4-panel después de aplicar CSS.") from exc
    for _ in range(10):
        result = subprocess.run(["pgrep", "-x", "xfce4-panel"], capture_output=True, text=True, check=False)
        if result.returncode == 0:
            return
        time.sleep(0.5)
    raise RecoveryError("xfce4-panel no reapareció tras el reinicio controlado.")


def panel_accent_apply() -> dict:
    css, checkpoint_dir, previous_copy = panel_css_paths()
    if css.is_symlink() or not css.is_file():
        raise RecoveryError("gtk.css debe ser un archivo regular; se negó a crear o seguir enlaces.")
    original = css.read_bytes()
    record_path = checkpoint_dir / "rollback.json"
    if checkpoint_dir.is_symlink():
        raise RecoveryError("El checkpoint del acento de panel es un enlace simbólico.")
    if checkpoint_dir.exists():
        if record_path.is_symlink() or not record_path.is_file() or not previous_copy.is_file():
            raise RecoveryError("El checkpoint del acento de panel está incompleto.")
        record = json.loads(record_path.read_text(encoding="utf-8"))
        if sha256_file(previous_copy) != record.get("previous_sha256"):
            raise RecoveryError("La copia previa de gtk.css no pasa SHA-256.")
        if record.get("applied"):
            start = original.find(b"/* BEGIN SINEOS SDE ALPHA 0.1 PANEL ACCENT */")
            end = original.find(b"/* END SINEOS SDE ALPHA 0.1 PANEL ACCENT */")
            if start >= 0 and end >= start and hashlib.sha256(original[start:end + len(b"/* END SINEOS SDE ALPHA 0.1 PANEL ACCENT */")]).hexdigest() == record.get("applied_block_sha256"):
                return {"status": "already_applied", "scope": "panel and GTK application accent states"}
            raise RecoveryError("gtk.css cambió después de aplicar SDE; se preservó.")
        if hashlib.sha256(original).hexdigest() != record.get("previous_sha256"):
            raise RecoveryError("gtk.css cambió desde el rollback; se preservó.")
        separator = record.get("added_separator", False)
        record["applied_block_sha256"] = hashlib.sha256(PANEL_ACCENT_BLOCK).hexdigest()
        record["added_trailing_newline"] = True
    else:
        if b"BEGIN SINEOS SDE ALPHA 0.1 PANEL ACCENT" in original:
            raise RecoveryError("El bloque SDE ya existe en gtk.css.")
        checkpoint_dir.mkdir(parents=True, mode=0o700)
        shutil.copy2(css, previous_copy)
        os.chmod(previous_copy, 0o600)
        separator = bool(original and not original.endswith(b"\n"))
        record = {"css_path": str(css), "previous_sha256": hashlib.sha256(original).hexdigest(),
                  "applied_block_sha256": hashlib.sha256(PANEL_ACCENT_BLOCK).hexdigest(),
                  "previous_copy": previous_copy.name, "added_separator": separator,
                  "added_trailing_newline": True, "applied": False, "rollback_tested": False}
        atomic_write_json(record_path, record)
    applied = original + (b"\n" if separator else b"") + PANEL_ACCENT_BLOCK + b"\n"
    try:
        atomic_write_bytes(css, applied, stat.S_IMODE(css.stat().st_mode))
        panel_restart()
        record["applied"] = True
        record["applied_file_sha256"] = hashlib.sha256(applied).hexdigest()
        atomic_write_json(checkpoint_dir / "rollback.json", record)
    except Exception:
        atomic_copy_file(previous_copy, css)
        try:
            panel_restart()
        except RecoveryError:
            pass
        raise
    return {"status": "applied", "scope": "panel and GTK application accent states", "rollback_checkpoint": str(checkpoint_dir)}


def panel_accent_rollback() -> dict:
    css, checkpoint_dir, previous_copy = panel_css_paths()
    record_path = checkpoint_dir / "rollback.json"
    if checkpoint_dir.is_symlink() or record_path.is_symlink() or not record_path.is_file():
        raise RecoveryError("No existe un checkpoint válido del acento de panel.")
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RecoveryError("Checkpoint del acento de panel inválido.") from exc
    if record.get("css_path") != str(css) or not previous_copy.is_file() or previous_copy.is_symlink():
        raise RecoveryError("Rutas del checkpoint de panel no coinciden.")
    if sha256_file(previous_copy) != record.get("previous_sha256"):
        raise RecoveryError("La copia previa de gtk.css no pasa SHA-256.")
    if not css.is_file() or css.is_symlink():
        raise RecoveryError("gtk.css cambió de tipo; no se sobrescribió.")
    content = css.read_bytes()
    begin = b"/* BEGIN SINEOS SDE ALPHA 0.1 PANEL ACCENT */"
    end = b"/* END SINEOS SDE ALPHA 0.1 PANEL ACCENT */"
    start, finish = content.find(begin), content.find(end)
    if start < 0:
        if hashlib.sha256(content).hexdigest() == record.get("previous_sha256"):
            return {"status": "already_rolled_back", "rollback_tested": record.get("rollback_tested", False)}
        previous_bytes = previous_copy.read_bytes()
        if content == previous_bytes + b"\n":
            atomic_copy_file(previous_copy, css)
            panel_restart()
            record["rollback_tested"] = True
            atomic_write_json(record_path, record)
            return {"status": "rolled_back_exactly", "rollback_tested": True}
        raise RecoveryError("El bloque SDE no está y gtk.css tiene cambios; se preservó.")
    finish += len(end)
    block = content[start:finish]
    if hashlib.sha256(block).hexdigest() != record.get("applied_block_sha256"):
        conflict = checkpoint_dir / ("conflict-" + hashlib.sha256(content).hexdigest()[:12] + ".gtk.css")
        if not conflict.exists() and not conflict.is_symlink():
            atomic_write_bytes(conflict, content, 0o600)
        raise RecoveryError("El bloque administrado fue editado; se guardó el conflicto sin sobrescribir.")
    prefix = content[:start]
    if record.get("added_separator") and prefix.endswith(b"\n"):
        prefix = prefix[:-1]
    suffix = content[finish:]
    if record.get("added_trailing_newline", True) and suffix.startswith(b"\n"):
        suffix = suffix[1:]
    restored = prefix + suffix
    old_mode = stat.S_IMODE(css.stat().st_mode)
    atomic_write_bytes(css, restored, old_mode)
    try:
        panel_restart()
    except Exception:
        atomic_write_bytes(css, content, old_mode)
        try:
            panel_restart()
        except RecoveryError:
            pass
        raise
    record["applied"] = False
    record["rollback_tested"] = True
    atomic_write_json(record_path, record)
    return {"status": "rolled_back", "rollback_tested": True}


def panel_accent_status() -> dict:
    css, checkpoint_dir, _previous_copy = panel_css_paths()
    if not css.is_file() or css.is_symlink():
        return {"status": "missing_css"}
    if not (checkpoint_dir / "rollback.json").is_file():
        return {"status": "not_applied"}
    record = json.loads((checkpoint_dir / "rollback.json").read_text(encoding="utf-8"))
    content = css.read_bytes()
    begin = b"/* BEGIN SINEOS SDE ALPHA 0.1 PANEL ACCENT */"
    end = b"/* END SINEOS SDE ALPHA 0.1 PANEL ACCENT */"
    start, finish = content.find(begin), content.find(end)
    if start >= 0 and finish >= start:
        finish += len(end)
        block_hash = hashlib.sha256(content[start:finish]).hexdigest()
        status = "applied" if block_hash == record.get("applied_block_sha256") else "managed_block_conflict"
    else:
        status = "baseline" if hashlib.sha256(content).hexdigest() == record.get("previous_sha256") else "external_css_change"
    return {"status": status,
            "rollback_tested": record.get("rollback_tested", False)}


def restore_dry_run(backup: Path) -> None:
    backup = backup.expanduser().absolute()
    verify_backup(backup)
    manifest = read_manifest(backup)
    conflicts = 0
    actions = 0
    for entry in sorted(manifest["entries"], key=lambda item: (item["priority"], item["source"])):
        destination = Path(entry["source"])
        if entry["type"] == "directory":
            if destination.is_dir() and not destination.is_symlink():
                state = "sin cambios"
            elif destination.exists() or destination.is_symlink():
                state = "CONFLICTO (el destino no es un directorio; no sobrescribiría)"
                conflicts += 1
            else:
                state = "restauraría directorio (destino ausente)"
                actions += 1
            permission = "requiere root" if str(destination).startswith("/etc/") else "usuario"
            print(f"{state}: {destination} [{permission}]")
            continue
        if entry["type"] == "file":
            saved_digest = entry["sha256"]
        else:
            saved_digest = "symlink:" + entry["target"]
        actual = current_digest(destination) if destination.exists() or destination.is_symlink() else None
        if actual == saved_digest:
            state = "sin cambios"
        elif actual is None and not destination.exists() and not destination.is_symlink():
            state = "restauraría (destino ausente)"
            actions += 1
        elif actual is None:
            state = "CONFLICTO (el tipo del destino difiere; no sobrescribiría)"
            conflicts += 1
        else:
            state = "CONFLICTO (el estado actual difiere; no sobrescribiría)"
            conflicts += 1
        permission = "requiere root" if str(destination).startswith("/etc/") else "usuario"
        print(f"{state}: {destination} [{permission}]")
    print(f"Dry-run terminado: {actions} acciones, {conflicts} conflictos; no se modificó ningún archivo.")
    if conflicts:
        raise RecoveryError("Dry-run detectó conflictos; no se puede restaurar sin revisión.")


def ensure_shadow_parent(target: Path, destination: Path) -> None:
    relative = destination.relative_to(target)
    current = target
    for part in relative.parts[:-1]:
        current = current / part
        if current.is_symlink():
            raise RecoveryError(f"Directorio padre enlazado fuera del destino aislado: {current.relative_to(target)}")
        if current.exists() and not current.is_dir():
            raise RecoveryError(f"El padre del destino no es un directorio: {current.relative_to(target)}")
        if not current.exists():
            current.mkdir(mode=0o700)


def shadow_restore(backup: Path, target: Path, stop_after: int | None = None) -> None:
    backup = backup.expanduser().absolute()
    target = target.expanduser().absolute()
    temp_root = Path(tempfile.gettempdir()).resolve()
    if target == temp_root or not target.is_relative_to(temp_root):
        raise RecoveryError(f"La restauración aislada solo acepta destinos dentro de {temp_root}.")
    if target.resolve() != target:
        raise RecoveryError("El destino aislado no puede contener enlaces simbólicos en su ruta.")
    verify_backup(backup)
    journal = target / "restore-state.json"
    resuming = target.exists() or target.is_symlink()
    if resuming:
        if target.is_symlink() or not target.is_dir() or not journal.is_file():
            raise RecoveryError("El destino existe pero no contiene un estado de restauración reanudable.")
    else:
        target.mkdir(parents=True, mode=0o700)
    manifest = read_manifest(backup)
    backup_id = sha256_file(backup / "manifest.json")
    if resuming:
        try:
            state = json.loads(journal.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RecoveryError("restore-state.json no se puede leer o no contiene JSON válido.") from exc
        expected_keys = {entry["backup_path"] for entry in manifest["entries"]}
        if (not isinstance(state, dict) or state.get("schema_version") != 1
                or state.get("backup_manifest_sha256") != backup_id
                or state.get("status") not in {"in_progress", "complete"}
                or not isinstance(state.get("completed"), list)
                or any(not isinstance(key, str) or key not in expected_keys for key in state["completed"])):
            raise RecoveryError("El checkpoint no coincide con la restauración interrumpida.")
        completed = set(state.get("completed", []))
    else:
        completed = set()
        state = {"schema_version": 1, "backup_manifest_sha256": backup_id,
                 "status": "in_progress", "completed": []}

    def save_state(status: str) -> None:
        state["status"] = status
        state["completed"] = sorted(completed)
        atomic_write_json(journal, state)

    try:
        save_state("in_progress")
        processed_now = 0
        for entry in manifest["entries"]:
            key = entry["backup_path"]
            if key in completed:
                continue
            source = backup / entry["backup_path"]
            destination = target / entry["backup_path"]
            ensure_shadow_parent(target, destination)
            if entry["type"] == "directory":
                if destination.exists() and (destination.is_symlink() or not destination.is_dir()):
                    raise RecoveryError(f"Conflicto en destino aislado: {key}")
                destination.mkdir(parents=True, exist_ok=True, mode=0o700)
            elif entry["type"] == "symlink":
                if destination.exists() or destination.is_symlink():
                    raise RecoveryError(f"Conflicto en destino aislado: {key}")
                destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                os.symlink(os.readlink(source), destination)
            elif entry["type"] == "file":
                if destination.exists() or destination.is_symlink():
                    raise RecoveryError(f"Conflicto en destino aislado: {key}")
                destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                atomic_copy_file(source, destination)
            completed.add(key)
            save_state("in_progress")
            processed_now += 1
            if stop_after is not None and processed_now >= stop_after:
                print(f"SIMULATED INTERRUPTION: checkpoint saved after {processed_now} entries; resume with the same --target.")
                return
        for entry in manifest["entries"]:
            restored = target / entry["backup_path"]
            if entry["type"] == "directory":
                if restored.is_symlink() or not restored.is_dir():
                    raise RecoveryError(f"Directorio restaurado ausente o inválido: {entry['backup_path']}")
            elif entry["type"] == "file":
                if restored.is_symlink() or not restored.is_file() or sha256_file(restored) != entry["sha256"]:
                    raise RecoveryError(f"SHA-256 o tipo restaurado no coincide: {entry['backup_path']}")
            elif entry["type"] == "symlink":
                if not restored.is_symlink() or os.readlink(restored) != entry["target"]:
                    raise RecoveryError(f"Enlace restaurado no coincide: {entry['backup_path']}")
        save_state("complete")
    except Exception:
        # Preserve the journal and completed entries so a later invocation can resume.
        raise
    print(f"PASS: restauración aislada verificada: {target}")
    print("El destino temporal se conserva para inspección y no contiene cambios del escritorio activo.")


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Respaldo y validación reversible de SDE Alpha 0.1.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    backup = subparsers.add_parser("backup", help="Crear el checkpoint pre-SDE inmutable.")
    backup_sub = backup.add_subparsers(dest="backup_action", required=True)
    create = backup_sub.add_parser("create")
    create.add_argument("--output", type=Path, default=default_backup())
    verify = subparsers.add_parser("verify", help="Verificar estructura y SHA-256.")
    verify.add_argument("--backup", type=Path, default=default_backup())
    restore = subparsers.add_parser("restore", help="Simular restore o probarlo aislado.")
    restore.add_argument("target_name", choices=["pre-sde"])
    restore_group = restore.add_mutually_exclusive_group(required=True)
    restore_group.add_argument("--dry-run", action="store_true")
    restore_group.add_argument("--target", type=Path, help="Destino aislado; permite reanudar usando el mismo destino.")
    restore.add_argument("--stop-after", type=int, help=argparse.SUPPRESS)
    ownership = subparsers.add_parser("ownership-rollback", help="Aplicar rollback ownership solo dentro de un root aislado.")
    ownership.add_argument("--root", type=Path, required=True, help="Root de prueba aislado; no usar / ni el sistema activo.")
    ownership.add_argument("--ledger", type=Path, required=True)
    uninstall = subparsers.add_parser("ownership-uninstall", help="Retirar cambios propios usando las mismas reglas seguras.")
    uninstall.add_argument("--root", type=Path, required=True)
    uninstall.add_argument("--ledger", type=Path, required=True)
    record = subparsers.add_parser("ownership-record", help="Registrar estado aplicado en root aislado marcado.")
    record.add_argument("--root", type=Path, required=True)
    record.add_argument("--ledger", type=Path, required=True)
    record.add_argument("--component", required=True)
    record.add_argument("--path", required=True, help="Ruta relativa al root aislado.")
    record.add_argument("--owner-type", choices=["owned", "managed-block", "observed"], required=True)
    record.add_argument("--restore-method", required=True)
    record.add_argument("--previous-copy", type=Path)
    record.add_argument("--previous-absent", action="store_true", help="Confirma que SDE creó el archivo desde cero.")
    record.add_argument("--severity", choices=["minor", "important", "critical"], default="minor")
    apply = subparsers.add_parser("ownership-apply", help="Aplicar un cambio de prueba, respaldar baseline y registrarlo.")
    apply.add_argument("--root", type=Path, required=True)
    apply.add_argument("--ledger", type=Path, required=True)
    apply.add_argument("--component", required=True)
    apply.add_argument("--path", required=True)
    apply.add_argument("--owner-type", choices=["owned", "managed-block", "observed"], required=True)
    apply.add_argument("--restore-method", required=True)
    apply.add_argument("--source", type=Path)
    apply.add_argument("--severity", choices=["minor", "important", "critical"], default="minor")
    check = subparsers.add_parser("ownership-check", help="Comparar ledger y estado actual sin escribir.")
    check.add_argument("--root", type=Path, required=True)
    check.add_argument("--ledger", type=Path, required=True)
    subparsers.add_parser("ownership-host-smoke", help="Ensayo reversible en archivos temporales del estado del usuario; no toca XFCE/LightDM.")
    subparsers.add_parser("wallpaper-status", help="Leer estado del primer incremento visual SDE.")
    subparsers.add_parser("wallpaper-apply", help="Aplicar el wallpaper Alpha 0.1 al eDP-1 con checkpoint previo.")
    subparsers.add_parser("wallpaper-rollback", help="Restaurar el wallpaper anterior si el estado coincide.")
    subparsers.add_parser("cursor-status", help="Leer estado del cursor SDE.")
    subparsers.add_parser("cursor-apply", help="Seleccionar Breeze como cursor XFCE con checkpoint previo.")
    subparsers.add_parser("cursor-rollback", help="Restaurar el cursor previo si XFConf coincide.")
    subparsers.add_parser("panel-accent-status", help="Leer estado del acento SDE del panel.")
    subparsers.add_parser("panel-accent-apply", help="Aplicar acento azul/cian al hover y selección del panel.")
    subparsers.add_parser("panel-accent-rollback", help="Retirar solo el bloque SDE del CSS y reiniciar el panel.")
    restore.add_argument("--backup", type=Path, default=default_backup())
    return parser


def main(argv: list[str] | None = None) -> int:
    args = make_parser().parse_args(argv)
    try:
        if args.command == "backup":
            backup_create(args.output)
            return 0
        if args.command == "verify":
            verify_backup(args.backup)
            return 0
        if args.command == "restore" and args.dry_run:
            restore_dry_run(args.backup)
            return 0
        if args.command == "restore" and args.target:
            if args.stop_after is not None and args.stop_after < 1:
                raise RecoveryError("--stop-after debe ser mayor que cero.")
            shadow_restore(args.backup, args.target, args.stop_after)
            return 0
        if args.command == "ownership-rollback":
            result = ownership_rollback(args.root, args.ledger)
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "ownership-uninstall":
            result = ownership_uninstall(args.root, args.ledger)
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "ownership-record":
            result = ownership_record(args.root, args.ledger, args.component, args.path,
                                      args.owner_type, args.restore_method, args.previous_copy,
                                      args.severity, args.previous_absent)
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "ownership-apply":
            result = ownership_apply(args.root, args.ledger, args.component, args.path,
                                     args.owner_type, args.restore_method, args.source, args.severity)
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "ownership-check":
            result = ownership_check(args.root, args.ledger)
            print(json.dumps(result, indent=2))
            return 1 if result["conflict_count"] else 0
        if args.command == "ownership-host-smoke":
            result = ownership_host_smoke()
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "wallpaper-status":
            print(json.dumps(wallpaper_status(), indent=2))
            return 0
        if args.command == "wallpaper-apply":
            print(json.dumps(wallpaper_apply(), indent=2))
            return 0
        if args.command == "wallpaper-rollback":
            print(json.dumps(wallpaper_rollback(), indent=2))
            return 0
        if args.command == "cursor-status":
            print(json.dumps(cursor_status(), indent=2))
            return 0
        if args.command == "cursor-apply":
            print(json.dumps(cursor_apply(), indent=2))
            return 0
        if args.command == "cursor-rollback":
            print(json.dumps(cursor_rollback(), indent=2))
            return 0
        if args.command == "panel-accent-status":
            print(json.dumps(panel_accent_status(), indent=2))
            return 0
        if args.command == "panel-accent-apply":
            print(json.dumps(panel_accent_apply(), indent=2))
            return 0
        if args.command == "panel-accent-rollback":
            print(json.dumps(panel_accent_rollback(), indent=2))
            return 0
    except RecoveryError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERROR: operación local incompleta ({exc.__class__.__name__}).", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
