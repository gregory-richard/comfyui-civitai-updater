"""
ComfyUI entrypoint for the Civitai Updater plugin.

This is the last release. When Warp Studio is installed and will run, the package
stays off: no nodes, no web directory, no routes. Warp Studio switches itself off
while a WarpPipe before 5.1.0 is active, so Civitai Updater then stays on.
"""

import logging

_log = logging.getLogger(__name__)


def _warp_studio_takes_over() -> bool:
    try:
        import folder_paths  # type: ignore

        try:
            from .comfy_updater.successor import warp_studio_takes_over
        except ImportError:  # pragma: no cover - pytest may import this file as a bare module
            from comfy_updater.successor import warp_studio_takes_over

        from pathlib import Path

        return warp_studio_takes_over(
            [Path(p) for p in folder_paths.get_folder_paths("custom_nodes")],
            Path(__file__).resolve().parent,
        )
    except ImportError:
        return False  # not running inside ComfyUI
    except Exception as exc:  # never break the import
        _log.warning("Civitai Updater could not check for Warp Studio: %s", exc)
        return False


def _warp_studio_migrated() -> bool:
    """True once Warp Studio has copied this package's data (its marker exists)."""
    try:
        import folder_paths  # type: ignore

        try:
            from .comfy_updater.successor import warp_studio_migrated
        except ImportError:  # pragma: no cover - pytest may import this file as a bare module
            from comfy_updater.successor import warp_studio_migrated

        return warp_studio_migrated(folder_paths.get_user_directory())
    except Exception:  # an unknown user folder counts as not copied yet
        return False


if _warp_studio_takes_over():
    NODE_CLASS_MAPPINGS = {}
    NODE_DISPLAY_NAME_MAPPINGS = {}
    __all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
    # The data lives in this package's folder until Warp Studio has copied it, so
    # uninstalling before then would delete it.
    if _warp_studio_migrated():
        _log.info(
            "Civitai Updater stays off: Warp Studio is installed and does everything this package did. "
            "You can uninstall Civitai Updater."
        )
    else:
        _log.info(
            "Civitai Updater stays off: Warp Studio is installed and does everything this package did. "
            "Restart ComfyUI once more so Warp Studio can copy your data, then you can uninstall "
            "Civitai Updater."
        )
else:
    try:
        from .comfy_updater.node_info import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS, comfy_entrypoint
        from .comfy_updater.plugin import initialize_plugin
    except ImportError:  # pragma: no cover - pytest may import this file as a bare module
        from comfy_updater.node_info import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS, comfy_entrypoint
        from comfy_updater.plugin import initialize_plugin

    WEB_DIRECTORY = "./js"

    initialize_plugin()

    __all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY", "comfy_entrypoint"]
