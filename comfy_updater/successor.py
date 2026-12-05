"""Detects the package that replaced Civitai Updater (Warp Studio), and whether it will run.

Warp Studio switches itself off while a WarpPipe before 5.1.0 or a Civitai Updater
before 1.10.0 is active. Civitai Updater only steps aside when Warp Studio will
actually run, so a WarpPipe from before 5.1.0 keeps it on: otherwise the panel
would be gone. The detection below mirrors Warp Studio's (studio/legacy.py).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

SUCCESSOR_NAME = "warp-studio"

# The other old package: while a version of it from before its goodbye release is
# active, Warp Studio stays off, so this package must stay on.
_OTHER = "warppipe"

# As in Warp Studio: the goodbye releases, and WarpPipe's project names before it
# became "warppipe".
_GOODBYE_VERSIONS = {"warppipe": (5, 1, 0), "civitai-updater": (1, 10, 0)}
_PROJECT_ALIASES = {"warp-pipe-comfyui": "warppipe", "comfyui-warppipe": "warppipe"}

# Warp Studio writes this once it has copied the old packages' data.
MIGRATION_MARKER = Path("warp-studio") / "migrated.json"

_PROJECT_SECTION = re.compile(r"^\s*\[project\]\s*$(.*?)(?=^\s*\[|\Z)", re.MULTILINE | re.DOTALL)
_NAME_LINE = re.compile(r"""^\s*name\s*=\s*["']([^"']+)["']""", re.MULTILINE)


def _project_name(pyproject: Path) -> str | None:
    try:
        text = pyproject.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    section = _PROJECT_SECTION.search(text)
    if not section:
        return None
    name = _NAME_LINE.search(section.group(1))
    return name.group(1).strip().lower() if name else None


def warp_studio_installed(custom_node_dirs: Iterable[Path]) -> bool:
    """True when an enabled custom node folder holds the warp-studio package."""
    for base in custom_node_dirs:
        try:
            children = list(Path(base).iterdir())
        except OSError:
            continue
        for child in children:
            if child.name.startswith(".") or child.name.endswith(".disabled"):
                continue
            if _project_name(child / "pyproject.toml") == SUCCESSOR_NAME:
                return True
    return False


def _project_values(folder: Path) -> dict:
    """The name and/or version in the [project] table, read as Warp Studio reads it."""
    try:
        text = (folder / "pyproject.toml").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return {}
    table = re.search(r"^\[project\]\s*$(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
    if not table:
        return {}
    values = {}
    for key in ("name", "version"):
        found = re.search(rf"^\s*{key}\s*=\s*[\"']([^\"']*)[\"']", table.group(1), re.MULTILINE)
        if found:
            values[key] = found.group(1)
    return values


def _version_tuple(version: str) -> tuple[int, int, int]:
    parts = []
    for piece in version.strip().split("."):
        leading = re.match(r"\d+", piece)
        if not leading:
            break
        parts.append(int(leading.group()))
    parts = [*parts, 0, 0, 0][:3]
    return parts[0], parts[1], parts[2]


def _old_package_names(custom_node_dirs: Iterable[Path], own_root: Path) -> set[str]:
    """The old packages Warp Studio would count as active (it stays off for them)."""
    try:
        own = Path(own_root).resolve()
    except OSError:
        own = Path(own_root)
    found = set()
    for directory in custom_node_dirs:
        directory = Path(directory)
        if not directory.is_dir():
            continue
        try:
            children = list(directory.iterdir())
        except OSError:
            # Warp Studio's own check fails here too, and it then runs in full.
            return set()
        for child in children:
            if child.name.startswith(".") or child.name.endswith(".disabled"):
                continue
            if not child.is_dir():
                continue
            try:
                if child.resolve() == own:
                    continue
            except OSError:
                continue
            values = _project_values(child)
            if "name" not in values:
                # No readable project name: recognise a clone by its files.
                if (child / "warp_pipe.py").is_file():
                    found.add("warppipe")
                elif (child / "comfy_updater" / "plugin.py").is_file():
                    found.add("civitai-updater")
                continue
            # Lowercased as Warp Studio does: "WarpPipe" is still warppipe.
            name = values["name"].strip().lower()
            name = _PROJECT_ALIASES.get(name, name)
            goodbye = _GOODBYE_VERSIONS.get(name)
            if goodbye and _version_tuple(values.get("version", "")) < goodbye:
                found.add(name)
    return found


def warp_studio_takes_over(custom_node_dirs: Iterable[Path], own_root: Path) -> bool:
    """True when Warp Studio is installed and will run, so this package stays off."""
    dirs = [Path(d) for d in custom_node_dirs]
    if not warp_studio_installed(dirs):
        return False
    return _OTHER not in _old_package_names(dirs, own_root)


def warp_studio_migrated(user_dir: Path) -> bool:
    """True once Warp Studio has copied this package's data to the user folder."""
    return (Path(user_dir) / MIGRATION_MARKER).exists()
