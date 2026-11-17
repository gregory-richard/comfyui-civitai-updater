from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from comfy_updater.successor import warp_studio_installed


def _make_package(parent: Path, folder: str, name: str) -> None:
    pkg = parent / folder
    pkg.mkdir(parents=True)
    (pkg / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "1.0.0"\n', encoding="utf-8"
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


if __name__ == "__main__":
    unittest.main()
