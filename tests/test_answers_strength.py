"""How sharp the answer book is (tools/answers_strength.py), and the pictures at the readers' limits (tools/answer_limits.py)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import answer_functions  # noqa: E402
import answer_limits  # noqa: E402
import answers  # noqa: E402
import answers_strength as strength  # noqa: E402

LISTED = json.loads((answers.BOOKS / "limits.json").read_text(encoding="utf-8"))


def number(module: str, name: str) -> strength.Number:
    return next(one for one in strength.numbers(module) if one.name == name)


@pytest.fixture(scope="module")
def unpacked(tmp_path_factory) -> Path:
    """Three pictures of the bar with Python's answers, as the tool hands them to its processes."""
    folder, asked = tmp_path_factory.mktemp("asked"), []
    for n in range(3):
        pixels, browser, letters = answer_limits.picture("bar", n)
        np.save(folder / f"{n}.npy", pixels)
        asked.append(strength.Asked(str(n), f"{n}.npy", browser, letters, answers.said(pixels, browser, letters)))
    (folder / "asked.json").write_text(json.dumps(asked), encoding="utf-8")
    return folder


def test_a_changed_number_takes_effect_and_the_right_one_changes_nothing(unpacked):
    ink = number("leafpeek.builtin.status_bar", "INK")
    assert strength.noticed(ink, ink.value, str(unpacked)) == []
    assert strength.noticed(ink, 250, str(unpacked)) and strength.noticed(ink, 250, str(unpacked)) != ["crashed"]


@pytest.mark.parametrize("module", strength.MODULES)
def test_every_module_still_loads_with_a_number_changed_to_itself(unpacked, module):
    """A module that did not load would look as if each of its changes were noticed."""
    one = next(strength.numbers(module), None)
    assert one is None or strength.noticed(one, one.value, str(unpacked)) == []


def test_a_number_is_changed_a_step_each_way():
    assert strength.steps(3) == (2, 4) and strength.steps(400) == (399, 401)
    assert strength.steps(0.995) == pytest.approx((0.9925, 0.9975)) and strength.steps(0.5) == pytest.approx((0.48, 0.52))


def test_a_comparison_is_turned_and_that_takes_effect(unpacked):
    turned = {one.value: strength.steps(one.value) for one in strength.comparisons("leafpeek.builtin.status_bar")}
    assert turned["0 >"] == ("0 >=",) and turned["0 >="] == ("0 >",)
    found = next(one for one in strength.comparisons("leafpeek.engine.analysis") if one.name.endswith("in _scale") and one.value == "0 <")
    loader = strength._Finder(found, "0 <=").find_spec(found.module).loader
    assert loader.get_code(found.module) != strength._Finder(found, "0 <").find_spec(found.module).loader.get_code(found.module)


def test_few_pictures_are_chosen_that_notice_every_change():
    chosen = strength._fewest({"a": ["one", "two"], "b": ["two"], "c": ["three"], "d": []})
    assert chosen == {"two": ["a", "b"], "three": ["c"]}


def test_the_pictures_at_limits_are_those_listed():
    listed = {name: pixels for name, pixels in answer_limits.chosen(answers.BOOKS / "limits.json")}
    folder = answers.BOOKS / "pictures"
    assert len(listed) == len(LISTED) and listed.keys() == {path.stem for path in folder.glob("limit-*.png")}
    for name in list(listed)[::10]:
        kept = answers.pictures.read(folder / f"{name}.png")
        # OpenCV enlarges a badge with other instructions on the Mac than on the PC, where the pictures were written
        assert kept.shape == listed[name].shape and cv2.absdiff(kept, listed[name]).max() <= answer_functions.APART["drawn_badge"], name


def test_a_named_number_that_nothing_asks_for_is_told(tmp_path):
    """The `constant` cases compare every listed number with the book. That a reader uses it they do not say, so they must not count here."""
    (tmp_path / "asked.json").write_text("[]", encoding="utf-8")
    (tmp_path / "functions").touch()
    assert "KEPT" in answer_functions.CONSTANTS["status_bar"].split()
    kept = number("leafpeek.builtin.status_bar", "KEPT")
    assert strength.judge(kept, str(tmp_path), False)[2] is False
    hand_seen = number("leafpeek.builtin.pointer", "HAND_SEEN")  # one that a function's own cases ask for
    assert strength.judge(hand_seen, str(tmp_path), False)[2] is True


def test_the_other_numbers_inside_functions_are_found_once_each():
    found = list(strength.inside("leafpeek.builtin.shop"))
    assert len({(one.line, one.column) for one in found}) == len(found)
    assert not {(one.line, one.column) for one in found} & {(one.line, one.column) for one in strength.numbers("leafpeek.builtin.shop")}
    assert any(one.name.endswith("in _rechargeable") and one.value == 9 for one in found)
    assert not any(one.value == 256 and "_text" in one.name for one in found)  # how many texts are kept changes no answer
