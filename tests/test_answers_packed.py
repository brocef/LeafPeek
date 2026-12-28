"""Packed arrays in answer books (tools/answers_packed.py), and the panels that a book names (rust/web/measure/reading.py)."""

from __future__ import annotations

import sys
import zlib
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import answers_packed  # noqa: E402


@pytest.mark.parametrize("array", [np.arange(600, dtype=np.uint8).reshape(10, 20, 3), np.eye(9, dtype=bool), np.linspace(-1, 1, 50, dtype=np.float32), np.zeros((0, 4), np.int32), np.arange(3)])
def test_an_array_comes_back_as_it_was(array):
    found = answers_packed.read_back(answers_packed.written({"a": [array, 1.5, None]}))["a"]
    assert found[1:] == [1.5, None]
    assert found[0].dtype == array.dtype and found[0].shape == array.shape and np.array_equal(found[0], array)


def test_only_an_array_that_gains_by_it_is_packed():
    assert answers_packed.written(np.zeros(63, np.uint8)).keys() == {"array", "shape", "kind"}
    assert answers_packed.written(np.zeros(64, np.uint8)).keys() == {"zlib", "shape", "kind"}


def test_arrays_packed_otherwise_are_the_same(monkeypatch):
    array, pack = np.arange(5000) % 77, zlib.compress
    one = answers_packed.written([array])
    monkeypatch.setattr(answers_packed.zlib, "compress", lambda data, _: pack(data, 1))
    other = answers_packed.written([array])
    assert one != other and answers_packed.same(one, other)
    assert not answers_packed.same(one, answers_packed.written([array + 1]))


def test_the_extensions_of_a_book_s_panels():
    sys.path.insert(0, str(ROOT / "rust" / "web" / "measure"))
    source = (ROOT / "rust" / "web" / "measure" / "reading.py").read_text(encoding="utf-8")
    from leafpeek.builtin import player_shop, shop
    from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
    names: dict = {}
    # not imported: that would put its clocks round the steps of `analyse` for all other tests
    exec(compile(source.replace("_steps = Steps()", ""), "reading.py", "exec"), names)
    every = tuple(panel.name for one in BUILT_IN_EXTENSIONS for panel in one.panels)
    assert names["asked_for"](every) == tuple(BUILT_IN_EXTENSIONS)
    assert names["asked_for"](["player_shop", "shop"]) == (shop.EXTENSION, player_shop.EXTENSION)
    with pytest.raises(ValueError):
        names["asked_for"](["no such"])
