"""What the Python tests themselves give to the layout (`Layout.place`), one case for each layout that a test makes. It is a plug-in for pytest:

    LEAFPEEK_PLACEMENTS=<file> PYTHONPATH=.:tools pytest -n 0 -p answers_overlay_parts.recorded tests/test_overlay_layout.py …
    leafpeek-dev overlay <file>

The file is not kept."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

import leafpeek
from leafpeek.host import overlay_layout as layout

from .made import rect
from .places import _placed

_place = layout.Layout.place
_layouts: dict[int, tuple[layout.Layout, dict[str, Any]]] = {}  # by their ids, which stay their own while they are held here
_cases: list[dict[str, Any]] = []
_test = ""


def _pair(given: Any) -> Any:
    return None if given is None else [float(given[0]), float(given[1])]


def _card(card: layout.CardBox) -> dict[str, Any]:
    """With its heights at every cap up to its own number of lines, after which they stay the same."""
    caps = range(max(card.units, layout.MOST_LINES) + 2)
    return {"name": card.name, "width": float(card.width), "units": card.units, "folded": bool(card.folded), "more_open": bool(card.more_open), "dragged": _pair(card.dragged), "unfold": bool(card.unfold),
            "heights": [float(card.height(cap)) for cap in caps], "open_heights": [float(card.opened_height(cap)) for cap in caps]}


def _recorded(self: layout.Layout, picture: Any, keep: Any, sizes: layout.Sizes, dock: Any, dock_dragged: Any, minimap_right: Any, notices: Any, cards: Any, window: Any, now: float) -> layout.Placement:
    step = {"picture": _pair(picture), "keep": [[rect(one.rect), one.name, one.dims, one.dims_dragged] for one in keep], "scale": float(sizes.u), "text_size": float(sizes.text_size), "dock": _pair(dock),
            "dock_dragged": _pair(dock_dragged), "minimap_right": None if minimap_right is None else float(minimap_right), "notices": _pair(notices), "cards": [_card(one) for one in cards],
            "window": None if window is None else rect(window), "now": float(now)}
    found = _place(self, picture, keep, sizes, dock, dock_dragged, minimap_right, notices, cards, window, now)
    if id(self) not in _layouts:
        _cases.append({"function": "placements", "case": _test, "arguments": {"steps": []}, "answer": []})
        _layouts[id(self)] = self, _cases[-1]
    _, case = _layouts[id(self)]
    case["arguments"]["steps"].append(step)
    case["answer"].append({"dock": _placed(found.dock), "notices": _placed(found.notices), "cards": {name: _placed(one) for name, one in found.cards.items()}})
    return found


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: pytest.Item) -> None:
    global _test
    _test = item.nodeid


def pytest_configure() -> None:
    layout.Layout.place = _recorded  # type: ignore[method-assign]


def pytest_unconfigure() -> None:
    layout.Layout.place = _place  # type: ignore[method-assign]
    lines = [{"book": "overlay", "format": 1, "leafpeek": leafpeek.__version__}, *_cases]
    Path(os.environ["LEAFPEEK_PLACEMENTS"]).write_text("".join(json.dumps(line, separators=(",", ":")) + "\n" for line in lines), encoding="ascii")
