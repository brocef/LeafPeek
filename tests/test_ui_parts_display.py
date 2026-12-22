"""The displays' lenient reader and the formats (UI parts item, plan step 2; spec criteria 3 and 9). The cases are the shared
files in tests/ui_parts/, which the web library's reader passes too."""

from __future__ import annotations

import json
import random
from pathlib import Path

import pytest

from leafpeek.host import ui_parts

FOLDER = Path(__file__).with_name("ui_parts")
DISPLAY = json.loads((FOLDER / "display.json").read_text(encoding="utf-8"))["cases"]
FORMATS = json.loads((FOLDER / "formats.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", DISPLAY, ids=[c["name"] for c in DISPLAY])
def test_the_reader_gives_each_display_case(case):
    assert ui_parts.read(case["plugin"]) == case["read"]


def test_a_cell_s_item_is_given_only_when_it_is_there():
    """Here and not in display.json until the web library reads `item`: its reader must pass every case there."""
    button = {"text": "b", "id": "b"}
    table = {"type": "table", "columns": ["", "", ""], "rows": [{"cells": [{"text": "a", "item": 2000000}, {"button": button, "item": 1}, "a"]}]}
    first, second, third = ui_parts.read({"panel": [table]})["panel"][0]["rows"][0]["cells"]
    assert first == third | {"item": 2000000} and "item" not in third
    assert (second["button"], second["item"]) == (button, 1)


def test_the_display_cases_cover_the_number_bounds():
    text = (FOLDER / "display.json").read_text(encoding="utf-8")
    assert "9007199254740992" in text and "1e400" in text and "1" + "0" * 400 in text and "9007199254740991" in text


@pytest.mark.parametrize("case", FORMATS["numbers"], ids=lambda c: f"{c['number']}/{c['decimals']}")
def test_numbers(case):
    assert ui_parts.number_text(case["number"], case["decimals"]) == case["text"]


@pytest.mark.parametrize("case", FORMATS["prices"], ids=lambda c: str(c["price"]))
def test_prices(case):
    assert (ui_parts.short_price(case["price"]), ui_parts.exact_price(case["price"])) == (case["text"], case["exact"])


def test_price_ranges_and_approximate_prices():
    for case in FORMATS["price_ranges"]:
        assert ui_parts.price_range_text(*case["price_range"], approx=case["approx"]) == case["text"]
    for case in FORMATS["approx_prices"]:
        assert ui_parts.price_text(case["price"], case["approx"]) == case["text"]


@pytest.mark.parametrize("case", FORMATS["ages"], ids=lambda c: str(c["seconds"]))
def test_ages(case):
    assert ui_parts.age_text(case["seconds"]) == case["text"]


@pytest.mark.parametrize("case", FORMATS["clocks"], ids=lambda c: str(c["time"]))
def test_clocks(case):
    assert ui_parts.clock_text(case["time"], case["zone"]) == case["text"]


def test_the_half_way_cases_the_spec_names_are_there():
    prices = {c["price"]: c["text"] for c in FORMATS["prices"]}
    assert (prices[999_499], prices[999_500], prices[1_225_000], prices[1_235_000]) == ("999K", "1.00M", "1.23M", "1.24M")


WORDS = ["type", "row", "pairs", "stat", "progress", "notice", "table", "section", "chart", "chips", "input", "panel", "shapes",
         "shape", "outline", "label", "line", "pieces", "text", "button", "id", "value", "cells", "rows", "columns", "parts",
         "series", "points", "band", "clip", "tone", "good", "mark", "strength", "x", "y", "width", "height", "x1", "price",
         "number", "spark", "time", "choices", "chosen", "total", "offset", "detail", "sort", "column", "price_range", "\ud800"]


def _random(chance: random.Random, depth: int = 0):
    roll = chance.random()
    if depth > 6 or roll < 0.3:
        return chance.choice([None, True, False, 0, -1, 2**53, 2**53 - 1, 10**400, float("inf"), 1.5, -0.0, "", chance.choice(WORDS),
                              chance.randrange(-10**6, 10**6), 10**chance.randrange(0, 500)])
    if roll < 0.6:
        return [_random(chance, depth + 1) for _ in range(chance.randrange(0, 5))]
    return {chance.choice(WORDS): _random(chance, depth + 1) for _ in range(chance.randrange(0, 6))}


def _random_part(chance: random.Random, depth: int = 0):
    """An object shaped like a part or shape, its fields given random values: parts nested in sections and details too."""
    if chance.random() < 0.5:
        kind = chance.choice(ui_parts.PARTS)
        found = {"type": kind}
        for name in ui_parts.FIELDS[kind]:
            if chance.random() < 0.8:
                found[name] = _random(chance, 4) if name not in ("parts", "detail") or depth > 4 else [_random_part(chance, depth + 1)]
        if kind == "table" and chance.random() < 0.5:
            found["rows"] = [{"cells": _random(chance, 5), "detail": [_random_part(chance, depth + 1)], "id": _random(chance, 6)}]
        return found
    kind = chance.choice(ui_parts.SHAPES)
    return {"shape": kind, **{name: _random(chance, 5) for name in ui_parts.SHAPE_FIELDS[kind] if chance.random() < 0.8}}


def test_the_reader_never_raises():
    chance = random.Random(20261215)
    for _ in range(1000):
        given = _random(chance)
        ui_parts.read({"panel": [_random_part(chance) for _ in range(3)], "shapes": [_random_part(chance) for _ in range(3)]})
        ui_parts.read(given)
        ui_parts.read({"panel": given if isinstance(given, list) else [given], "shapes": given if isinstance(given, list) else [given]})


@pytest.mark.parametrize("zone", ["Nowhere/Nothing", "../etc", ""])
def test_a_zone_this_computer_does_not_know_is_written_in_utc(zone):
    assert ui_parts.clock_text(1_765_807_392, zone) == "2025-12-15 14:03 UTC"
    assert ui_parts.clock_text(-62_135_596_800, zone) == "0001-01-01 00:00 UTC"
