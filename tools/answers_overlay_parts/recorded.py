"""What the Python tests themselves give to the layout (`Layout.place`), one case for each layout that a test makes, and to `plain_view.pieces`. It is a plug-in for pytest:

    LEAFPEEK_PLACEMENTS=<file> PYTHONPATH=.:tools pytest -n 0 -p answers_overlay_parts.recorded tests/test_overlay_layout.py …
    LEAFPEEK_PLACEMENTS=<file> LEAFPEEK_PIECES=<file> PYTHONPATH=.:tools pytest -n 0 -p answers_overlay_parts.recorded tests/test_plain_view.py
    leafpeek-dev overlay <file>

The files are not kept."""

from __future__ import annotations

import base64
import json
import os
import zlib
from pathlib import Path
from typing import Any

import numpy as np
import pytest

import leafpeek
from leafpeek import extend
from leafpeek.host import overlay_layout as layout
from leafpeek.host import plain_view

from .made import rect
from .places import _placed

_place = layout.Layout.place
_layouts: dict[int, tuple[layout.Layout, dict[str, Any]]] = {}  # by their ids, which stay their own while they are held here
_cases: list[dict[str, Any]] = []
_test = ""
_pieces = plain_view.pieces
_pictures: Any = None  # the file of the pieces, which are too many to hold


def _pair(given: Any) -> Any:
    return None if given is None else [float(given[0]), float(given[1])]


def _card(card: layout.CardBox) -> dict[str, Any]:
    """With its heights at every cap up to its own number of lines, after which they stay the same."""
    caps = range(max(card.units, layout.MOST_LINES) + 2)
    return {"name": card.name, "width": float(card.width), "units": card.units, "folded": bool(card.folded), "more_open": bool(card.more_open), "dragged": _pair(card.dragged), "unfold": bool(card.unfold),
            "heights": [float(card.height(cap)) for cap in caps], "open_heights": [float(card.opened_height(cap)) for cap in caps]}


def _recorded(self: layout.Layout, picture: Any, keep: Any, sizes: layout.Sizes, dock: Any, dock_dragged: Any, minimap_right: Any, notices: Any, cards: Any, window: Any, now: float) -> layout.Placement:
    step = {"picture": _pair(picture), "keep": [[rect(one.rect), one.name, one.dims, one.dims_dragged] for one in keep], "scale": float(sizes.u), "text_size": float(sizes.t), "dock": _pair(dock),
            "dock_dragged": _pair(dock_dragged), "minimap_right": None if minimap_right is None else float(minimap_right), "notices": _pair(notices), "cards": [_card(one) for one in cards],
            "window": None if window is None else rect(window), "now": float(now)}
    found = _place(self, picture, keep, sizes, dock, dock_dragged, minimap_right, notices, cards, window, now)
    if id(self) not in _layouts:
        _cases.append({"function": "placements", "case": _test, "arguments": {"steps": []}, "answer": []})
        _layouts[id(self)] = self, _cases[-1]
    _, case = _layouts[id(self)]
    case["arguments"]["steps"].append(step)
    case["answer"].append({"dock": _placed(found.dock), "notices": _placed(found.notices), "cards": {name: _placed(one) for name, one in sorted(found.cards.items())}})
    return found


def _line(what: Any) -> str:
    return json.dumps(what, separators=(",", ":")) + "\n"


def _recorded_pieces(whole: np.ndarray, name: str, place: extend.PanelPlace) -> list[plain_view.Rect]:
    found = _pieces(whole, name, place)
    picture = {"zlib": base64.b64encode(zlib.compress(np.ascontiguousarray(whole).tobytes(), 1)).decode(), "shape": list(whole.shape), "kind": "u1"}
    if extend.from_browser():  # the only pictures that it is made for
        arguments = {"picture": picture, "panel": name, "x": int(place.x), "y": int(place.y), "letters": extend.font_set(), "changes": [[]]}
        _pictures.write(_line({"function": "pieces", "case": _test, "arguments": arguments, "answer": [[[int(value) for value in part] for part in found]]}))
    return found


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: pytest.Item) -> None:
    global _test
    _test = item.nodeid


HEAD = {"book": "overlay", "format": 1, "leafpeek": leafpeek.__version__}


def pytest_configure() -> None:
    global _pictures
    if at := os.environ.get("LEAFPEEK_PIECES"):
        _pictures = open(at, "w", encoding="ascii", newline="\n")
        _pictures.write(_line(HEAD))
        plain_view.pieces = _recorded_pieces
    layout.Layout.place = _recorded  # type: ignore[method-assign]


def pytest_unconfigure() -> None:
    layout.Layout.place = _place  # type: ignore[method-assign]
    Path(os.environ["LEAFPEEK_PLACEMENTS"]).write_text("".join(map(_line, [HEAD, *_cases])), encoding="ascii", newline="\n")
    if _pictures is not None:
        plain_view.pieces = _pieces
        _pictures.close()
