"""Groups of a plugin's drawings, which a display hides without the plugin's knowing (work item 2026-12-23-the-overlay-keeps-its-own-settings)."""

from __future__ import annotations

import json

import pytest

import leafpeek
from leafpeek.engine.inputs import PushInput
from leafpeek.host import settings, ui_parts
from leafpeek.host.plugins import Drawing, Manifest
from leafpeek.host.settings import Group
from leafpeek.host.ui_parts import Wrong
from leafpeek.plugin import Box, Label, Notice, Plugin, Row, State, Text, When

GROUPS = (Group("counts", "How many."), Group("places", "Where.", False))


def test_groups_are_read_in_the_order_declared():
    block = {"counts": {"description": " How many. "}, "places": {"description": "Where.", "shown": False}}
    assert settings.groups(block, "tester") == (GROUPS, ()) and settings.groups(None, "tester") == ((), ())


@pytest.mark.parametrize("name, entry, rule", [
    ("Counts", {"description": "x"}, "lowercase"), (True, {"description": "x"}, "YAML"), ("counts", "How many.", "names and values"), ("counts", {}, "description"),
    ("counts", {"description": "x" * 121}, "120"), ("counts", {"description": "a\nb"}, "one line"), ("counts", {"description": "x", "shown": "yes"}, "true or false"),
    ("counts", {"description": "x", "default": True}, "only"), ("too long", {"description": "x"}, "digits")])
def test_a_wrong_group_is_left_out_and_the_others_stay(name, entry, rule):
    name = 16**5000 if name == "too long" else name  # YAML reads it, and Python cannot write it out
    found, (problem,) = settings.groups({name: entry, "places": {"description": "Where.", "shown": False}}, "tester")
    assert found == GROUPS[1:] and problem.startswith("tester: ") and rule in problem and len(problem) < 200


def test_a_plugin_has_at_most_eight_groups_and_a_block_that_is_no_list_gives_none():
    found, problems = settings.groups({f"g{n}": {"description": "x"} for n in range(10)}, "tester")
    assert [g.name for g in found] == [f"g{n}" for n in range(8)] and len(problems) == 2 and all("at most 8" in p for p in problems)
    assert settings.groups(["counts"], "tester")[0] == () and len(settings.groups(["counts"], "tester")[1]) == 1


def drawing(*items):
    plugin = Plugin()
    plugin.draw(lambda state: items)
    return json.loads(json.dumps(plugin.drawing(State(1.0, {}, {}))))


def test_when_puts_its_groups_on_every_shape_and_part_in_it():
    sent = drawing(Row("always"), When([Row("3 of them"), Box(1, 2, 3, 4), Label(1, 2, "here")], counts=True, places=False))
    assert [p.get("when") for p in sent["panel"]] == [None, {"counts": True, "places": False}] == [None, *{json.dumps(s["when"]): s["when"] for s in sent["shapes"]}.values()]
    assert len(sent["shapes"]) == 2
    made = Drawing.of(sent, GROUPS)
    assert [p.get("when") for p in made.panel] == [None, {"counts": True, "places": False}] and made.panel[1]["type"] == "row"  # today's row, converted


@pytest.mark.parametrize("groups", [{}, {"counts": 1}, {"counts": None}])
def test_when_needs_groups_that_are_true_or_false(groups):
    with pytest.raises(TypeError):
        When([Row("x")], **groups)


@pytest.mark.parametrize("when", [{"Garnet": True}, {"counts": 1}, {}, "counts", None, ["counts"]])
@pytest.mark.parametrize("kind", ["shapes", "panel"])
def test_the_host_refuses_a_when_that_is_wrong_and_never_quotes_it(when, kind):
    entry = {"shapes": {"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4}, "panel": {"type": "notice", "text": "x"}}[kind]
    message = {"shapes": [], "panel": [], kind: [{**entry, "when": when}]}
    with pytest.raises(Wrong) as refused:
        Drawing.of(message, GROUPS)
    assert "1: " in str(refused.value) and "Garnet" not in str(refused.value)


def test_a_when_has_no_place_inside_a_part_or_among_the_parts_for_web_pages():
    notice = {"type": "notice", "text": "x", "when": {"counts": True}}
    for message in ({"panel": [{"type": "section", "title": "s", "parts": [notice]}]}, {"panel": [], "web_panel": [notice]}):
        with pytest.raises(Wrong):
            Drawing.of({"shapes": [], **message}, GROUPS)


def test_a_display_draws_what_its_player_chose_and_the_rest_as_declared():
    view = {"groups": [{"name": g.name, "description": g.description, "shown": g.shown} for g in GROUPS], **Drawing.of(drawing(
        Row("always"), When([Row("counts"), Text(1, 2, "c")], counts=True), When([Row("places")], places=True), When([Row("counts alone")], counts=True, places=False)), GROUPS).to_json()}

    def drawn(chosen=None):
        found = ui_parts.read(view, chosen)
        return [p["pieces"][0]["text"] for p in found["panel"]], len(found["shapes"])

    assert drawn() == (["always", "counts", "counts alone"], 1) == drawn({}) == drawn({"gone": False})
    assert drawn({"counts": False}) == (["always"], 0) and drawn({"places": True}) == (["always", "counts", "places"], 1)


def test_the_view_names_each_plugin_s_groups_and_a_wrong_one_is_told(tmp_path):
    folder = tmp_path / "more" / "one"
    folder.mkdir(parents=True)
    (folder / "plugin.yaml").write_text("title: One\ncommand: [python, main.py]\non: false\ngroups:\n  counts: {description: How many., shown: false}\n  Bad: {description: x}\n",
                                        encoding="utf-8")
    assert Manifest.read(folder).groups == (Group("counts", "How many.", False),)
    view = leafpeek.Host(PushInput(), tmp_path / "player", [tmp_path / "more"]).view()
    entry, = (p for p in view["plugins"] if p["name"] == "one")
    assert entry["groups"] == [{"name": "counts", "description": "How many.", "shown": False}] and "the group Bad is left out" in view["notice"]


def test_a_notice_can_be_in_a_group():
    assert drawing(When([Notice("x")], counts=True))["panel"][0]["when"] == {"counts": True}
