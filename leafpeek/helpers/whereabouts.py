"""The event `whereabouts_changed` in words."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def said(data: Mapping[str, Any], world: str | None) -> str:
    """What changed, from the event's data. `world` is the one that was known before it: one that stayed is not named again."""
    server, channel = data["server"], data["channel"]
    if server is None:  # and with it the channel
        return "the world is not known any more"
    if server != world:
        return f"world {server}" if channel is None else f"world {server}, channel {channel}"
    return "the channel is not known any more" if channel is None else f"channel {channel}"
