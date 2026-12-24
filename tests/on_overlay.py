"""What a display draws of a plugin's drawing, by the groups that its player shows (docs/plugins.md, "Groups of drawings")."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from leafpeek.host.ui_parts import _holds
from leafpeek.plugin import Explains, When


def on_display(drawn: Iterable[Any], **shown: bool) -> list[Any]:
    """The shapes and parts that a plugin's draw function gave, taken out of their groups and of `Explains`, without those of the groups that are hidden (`name=False`)."""
    found: list[Any] = []
    for one in drawn:
        if not isinstance(one, When):
            found.append(one)
        elif _holds({"when": dict(one.groups)}, shown):
            found += one.items
    return [one.item if isinstance(one, Explains) else one for one in found]


def sent_on_display(message: Mapping[str, Any], **shown: bool) -> dict[str, Any]:
    """The same of the message a plugin sends, each shape and part without its `when`."""
    return {**message, **{kind: [{k: v for k, v in entry.items() if k != "when"} for entry in message[kind] if _holds(entry, shown)] for kind in ("shapes", "panel")}}
