"""The Mac platform layer (design section 5.3)."""

from __future__ import annotations


def _canvas():
    from leafpeek.platform.mac.overlay import MacCanvas

    return MacCanvas()


def platform():
    from leafpeek.platform import Platform
    from leafpeek.platform.mac.capture import MacFrameSource
    from leafpeek.platform.mac.permissions import MacPermissions
    from leafpeek.platform.mac.windows import MacWindowFinder

    return Platform(windows=MacWindowFinder(), frames=MacFrameSource(), permissions=MacPermissions(), overlay=_canvas)
