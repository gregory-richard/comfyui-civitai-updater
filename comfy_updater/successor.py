"""Detects the package that replaced Civitai Updater (Warp Studio)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

SUCCESSOR_NAME = "warp-studio"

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
