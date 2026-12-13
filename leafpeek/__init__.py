"""LeafPeek: read-only analysis of MapleStory Classic World from pictures of the screen.

See docs/design.md for the design.
"""

from __future__ import annotations

__version__ = "0.0.1"

_PUBLIC = {"Engine": "leafpeek.engine.loop", "LocalCapture": "leafpeek.engine.inputs", "Replay": "leafpeek.engine.inputs", "PushInput": "leafpeek.engine.inputs",
           "Host": "leafpeek.host.host", "Overlay": "leafpeek.overlay"}


def __getattr__(name: str):
    """Loads the engine only when a program uses it, so that the commands start quickly."""
    if name in _PUBLIC:
        from importlib import import_module

        return getattr(import_module(_PUBLIC[name]), name)
    raise AttributeError(f"module 'leafpeek' has no attribute {name!r}")
