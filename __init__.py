"""
ComfyUI entrypoint for the Civitai Updater plugin.

This is the last release. When Warp Studio is installed, the package stays off:
no nodes, no web directory, no routes.
"""

import logging

_log = logging.getLogger(__name__)


def _successor_installed() -> bool:
    try:
        import folder_paths  # type: ignore

        try:
            from .comfy_updater.successor import warp_studio_installed
        except ImportError:  # pragma: no cover - pytest may import this file as a bare module
            from comfy_updater.successor import warp_studio_installed

        from pathlib import Path

        return warp_studio_installed([Path(p) for p in folder_paths.get_folder_paths("custom_nodes")])
    except ImportError:
        return False  # not running inside ComfyUI
    except Exception as exc:  # never break the import
        _log.warning("Civitai Updater could not check for Warp Studio: %s", exc)
        return False


if _successor_installed():
    NODE_CLASS_MAPPINGS = {}
    NODE_DISPLAY_NAME_MAPPINGS = {}
    __all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
    _log.info(
        "Civitai Updater stays off: Warp Studio is installed and does everything this package did. "
        "You can uninstall Civitai Updater."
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
