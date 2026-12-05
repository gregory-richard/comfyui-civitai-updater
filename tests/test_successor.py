from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from comfy_updater.successor import warp_studio_installed, warp_studio_takes_over


def _make_package(parent: Path, folder: str, name: str, version: str = "1.0.0") -> None:
    pkg = parent / folder
    pkg.mkdir(parents=True)
    (pkg / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "{version}"\n', encoding="utf-8"
    )


class SuccessorTests(unittest.TestCase):
    def test_installed_when_warp_studio_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_package(root, "ComfyUI-WarpStudio", "warp-studio")
            self.assertTrue(warp_studio_installed([root]))

    def test_not_installed_when_disabled(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_package(root / ".disabled", "warp-studio", "warp-studio")
            _make_package(root, "warp-studio.disabled", "warp-studio")
            self.assertFalse(warp_studio_installed([root]))

    def test_not_installed_when_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_package(root, "other-node", "something-else")
            self.assertFalse(warp_studio_installed([root, root / "missing"]))


class TakesOverTests(unittest.TestCase):
    """Warp Studio stays off beside a WarpPipe before 5.1.0; the updater then stays on."""

    def _check(self, setup) -> bool:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _make_package(root, "ComfyUI-WarpStudio", "warp-studio")
            setup(root)
            return warp_studio_takes_over([root], root / "civitai-updater")

    def test_older_warppipe_names_keep_it_on(self):
        for name in ("comfyui-warppipe", "warp-pipe-comfyui"):
            with self.subTest(name=name):
                self.assertFalse(self._check(lambda root: _make_package(root, "old", name, "2.2.0")))

    def test_a_warppipe_named_in_capitals_keeps_it_on(self):
        # Warp Studio lowercases the name before it decides to stay off.
        for name in ("WarpPipe", "ComfyUI-WarpPipe"):
            with self.subTest(name=name):
                self.assertFalse(self._check(lambda root: _make_package(root, "old", name, "5.0.0")))

    def test_a_warppipe_clone_keeps_it_on(self):
        def setup(root):
            (root / "ComfyUI-WarpPipe").mkdir()
            (root / "ComfyUI-WarpPipe" / "warp_pipe.py").write_text("", encoding="utf-8")

        self.assertFalse(self._check(setup))

    def test_a_disabled_old_warppipe_does_not_count(self):
        def setup(root):
            _make_package(root / ".disabled", "ComfyUI-WarpPipe", "warppipe", "5.0.0")
            _make_package(root, "ComfyUI-WarpPipe.disabled", "warppipe", "5.0.0")

        self.assertTrue(self._check(setup))

    def test_not_without_warp_studio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertFalse(warp_studio_takes_over([root], root / "civitai-updater"))


if __name__ == "__main__":
    unittest.main()
