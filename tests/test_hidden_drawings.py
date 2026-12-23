"""What is left on the game when groups of drawings are hidden is what it was before the overlay kept its own settings (hidden_drawings.py)."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

import hidden_drawings
from hidden_drawings import DEBUGGER, FIXTURE, MARKET, SCENES, TEXT_SIZES, choices, debugger_choices, messages, named
from leafpeek.plugins.debugger import main as debugger
from test_debugger import everything, fresh, level_up  # noqa: F401  (`fresh` is a fixture)

BEFORE = json.loads(FIXTURE.read_text(encoding="utf-8"))


@pytest.mark.parametrize("size", TEXT_SIZES)
@pytest.mark.parametrize("scene", SCENES)
def test_every_combination_of_the_market_analyzer_s_groups_leaves_what_it_left_before(scene, size):
    before = hidden_drawings.read(BEFORE[f"{scene} at {size}"])
    assert len(before) == 2 ** len(MARKET)
    for choice in choices(MARKET):
        found = messages(SCENES[scene](size, {f"show_{name}": on for name, on in choice.items()}))
        assert found == before[named(choice)], named(choice)


def test_each_of_the_debugger_s_groups_hides_what_its_setting_hid(fresh):  # noqa: F811
    before = hidden_drawings.read(BEFORE["the debugger"])
    assert len(before) == len(DEBUGGER) + 2
    level_up()
    for choice in debugger_choices():
        debugger.plugin.receive({"type": "settings", "settings": {f"show_{name}": on for name, on in choice.items()}})
        assert messages(debugger.draw(replace(everything(), text_size=1.2))) == before[named(choice)], named(choice)
