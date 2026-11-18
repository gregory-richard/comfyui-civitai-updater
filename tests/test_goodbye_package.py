"""The package entrypoint beside Warp Studio: stays off only when Warp Studio will run."""

from __future__ import annotations

import importlib.util
import logging
import sys
import types
import uuid
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

OFF = "Civitai Updater stays off: Warp Studio is installed and does everything this package did."
MIGRATED = OFF + " You can uninstall Civitai Updater."
NOT_YET = (
    OFF + " Restart ComfyUI once more so Warp Studio can copy your data, then you can"
    " uninstall Civitai Updater."
)


def _write_pyproject(folder: Path, name: str, version: str = "1.0.0") -> Path:
    folder.mkdir(parents=True)
    (folder / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "{version}"\n', encoding="utf-8"
    )
    return folder


def _write_warp_studio(custom: Path) -> None:
    # A Warp Studio checkout holds both old packages' files; its name keeps it from
    # counting as either.
    folder = _write_pyproject(custom / "ComfyUI-WarpStudio", "warp-studio")
    (folder / "warp_pipe.py").write_text("", encoding="utf-8")
    (folder / "comfy_updater").mkdir()
    (folder / "comfy_updater" / "plugin.py").write_text("", encoding="utf-8")


@pytest.fixture
def env(tmp_path):
    custom = tmp_path / "custom_nodes"
    custom.mkdir()
    user = tmp_path / "user"
    user.mkdir()
    return custom, user


@pytest.fixture
def load(monkeypatch):
    """Load __init__.py as a fresh package. Returns (package, initialize_plugin calls)."""
    names = []

    def _load(custom: Path, user: Path | None = None):
        name = "_cu_goodbye_test_" + uuid.uuid4().hex
        names.append(name)
        fake = types.ModuleType("folder_paths")
        fake.get_folder_paths = lambda kind: [str(custom)]
        if user is not None:
            fake.get_user_directory = lambda: str(user)
        monkeypatch.setitem(sys.modules, "folder_paths", fake)
        # Stand in for the plugin, so loading the package never registers routes or
        # writes data next to the code.
        calls = []
        plugin = types.ModuleType(f"{name}.comfy_updater.plugin")
        plugin.initialize_plugin = lambda: calls.append("initialize_plugin")
        monkeypatch.setitem(sys.modules, f"{name}.comfy_updater.plugin", plugin)
        spec = importlib.util.spec_from_file_location(
            name, ROOT / "__init__.py", submodule_search_locations=[str(ROOT)]
        )
        package = importlib.util.module_from_spec(spec)
        monkeypatch.setitem(sys.modules, name, package)
        spec.loader.exec_module(package)
        return package, calls

    yield _load
    for key in [k for k in sys.modules if any(k.startswith(n + ".") for n in names)]:
        del sys.modules[key]


def _off(package, calls) -> None:
    assert package.NODE_CLASS_MAPPINGS == {}
    assert package.NODE_DISPLAY_NAME_MAPPINGS == {}
    assert not hasattr(package, "WEB_DIRECTORY")
    assert not hasattr(package, "comfy_entrypoint")
    assert calls == []
    assert f"{package.__name__}.comfy_updater.routes" not in sys.modules


def test_package_stays_off_with_warp_studio(env, load):
    custom, user = env
    _write_warp_studio(custom)
    _off(*load(custom, user))


def test_log_says_uninstall_once_warp_studio_has_copied_the_data(env, load, caplog):
    custom, user = env
    _write_warp_studio(custom)
    (user / "warp-studio").mkdir()
    (user / "warp-studio" / "migrated.json").write_text("{}", encoding="utf-8")
    caplog.set_level(logging.INFO)
    _off(*load(custom, user))
    assert MIGRATED in caplog.messages
    assert NOT_YET not in caplog.messages


def test_log_says_restart_before_warp_studio_has_copied_the_data(env, load, caplog):
    custom, user = env
    _write_warp_studio(custom)
    caplog.set_level(logging.INFO)
    _off(*load(custom, user))
    assert NOT_YET in caplog.messages
    assert MIGRATED not in caplog.messages


def test_log_says_restart_when_the_user_dir_is_unknown(env, load, caplog):
    custom, _ = env
    _write_warp_studio(custom)
    caplog.set_level(logging.INFO)
    _off(*load(custom, user=None))
    assert NOT_YET in caplog.messages


def test_stays_on_while_the_other_old_package_is_active(env, load):
    # Warp Studio switches itself off beside WarpPipe 5.0.0, so the panel stays here.
    custom, user = env
    _write_warp_studio(custom)
    _write_pyproject(custom / "ComfyUI-WarpPipe", "warppipe", "5.0.0")
    package, calls = load(custom, user)
    assert package.WEB_DIRECTORY == "./js"
    assert "CivitaiUpdaterStatus" in package.NODE_CLASS_MAPPINGS
    assert calls == ["initialize_plugin"]


def test_stays_off_when_the_other_is_a_goodbye_too(env, load):
    custom, user = env
    _write_warp_studio(custom)
    _write_pyproject(custom / "ComfyUI-WarpPipe", "warppipe", "5.1.0")
    _off(*load(custom, user))


def test_package_works_without_warp_studio(env, load):
    custom, user = env
    _write_pyproject(custom / "other-pack", "other-pack")
    package, calls = load(custom, user)
    assert package.WEB_DIRECTORY == "./js"
    assert calls == ["initialize_plugin"]
