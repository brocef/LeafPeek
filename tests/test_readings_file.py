"""What a report's readings.json holds, from a picture a real engine read."""

from __future__ import annotations

import dataclasses
import json
from datetime import datetime
from types import MappingProxyType

import pytest

import leafpeek
from leafpeek.builtin.player_shop import PlayerShop, PlayerShopRow
from leafpeek.engine.inputs import Observation
from leafpeek.engine.state import Accepted
from leafpeek.extend import Reading
from leafpeek.host.readings_file import REASONS, counted, readings_file
from leafpeek.plugins.market_analyzer import hovers, under_mouse
from test_status_bar import frame_with

FIELDS = ["format", "about", "readers", "created", "leafpeek", "font_set", "pictures_from", "picture", "values", "completed",
          "areas", "accepted", "withheld", "plugins"]


def kept_picture(name="level-41", at=0.0):
    """The picture a real engine keeps after reading `frame_with(name)`."""
    engine = leafpeek.Engine(frames=leafpeek.PushInput(clock=lambda: at), keep_last_picture=True)  # asked at once
    frame = frame_with(name, at=at)
    engine.process(Observation(at, frame.window, frame.pixels, None))
    return engine._kept_picture()


def test_the_fields_are_in_order_with_the_level_and_its_area():
    kept = kept_picture()
    dump = readings_file(kept, "level", ["level_badge"])
    assert list(dump) == FIELDS
    assert (dump["format"], dump["about"], dump["readers"], dump["leafpeek"]) == (1, "level", ["level_badge"], leafpeek.__version__)
    assert datetime.fromisoformat(dump["created"]).utcoffset() is not None
    assert dump["font_set"] == kept.font_set and dump["pictures_from"] == kept.pictures_from
    assert dump["picture"] == {"width": 1366, "height": 768}
    assert dump["values"]["level"] == {"value": 41, "reason": ""}
    area = kept.areas["level_badge"]
    assert dump["areas"]["level_badge"] == {"x": area.x, "y": area.y, "width": area.width, "height": area.height,
                                            "reason": area.reason, "scale": area.scale}
    assert dump["accepted"]["level"] == {"value": 41, "seconds_old": 0.0, "visible": True}
    assert dump["completed"] == {}
    assert dump["withheld"] == ["player_shop.title", "player_shop.seller"]
    read, unread = counted(dump)
    assert read >= 1 and read + unread == len(dump["values"]) and unread == sum(v["value"] is None for v in dump["values"].values())
    json.dumps(dump, ensure_ascii=False)  # all of it can be written


def test_what_nobody_needed_counts_neither_as_read_nor_as_unread():
    kept = kept_picture()
    before = counted(readings_file(kept, "level", ["level_badge"]))
    more = {"shop": Reading.none("not_needed"), "player_shop": Reading.none("not_needed")}
    assert not {kept.readings[name].reason for name in more} & {"", "not_needed"}  # both counted as unread
    dump = readings_file(dataclasses.replace(kept, readings=MappingProxyType({**kept.readings, **more})), "level", ["level_badge"])
    assert counted(dump) == (before[0], before[1] - 2) and dump["values"]["shop"] == {"value": None, "reason": "not_needed"}


def test_other_players_words_are_withheld():
    shop = PlayerShop("Cheap Things", "Someone", (PlayerShopRow("Leaf", 4000000, "etc", 3, 1, 10, False, (5, 156, 199, 36)),), True, True)
    kept = kept_picture()
    kept = dataclasses.replace(kept, readings=MappingProxyType({**kept.readings, "player_shop": Reading(shop)}),
                               completed=MappingProxyType({"player_shop": Reading(shop)}),
                               values=MappingProxyType({**kept.values, "player_shop": Accepted(shop, 0.0, True)}))
    dump = readings_file(kept, "item", ["player_shop"])
    text = json.dumps(dump, ensure_ascii=False)
    assert "Cheap Things" not in text and "Someone" not in text
    for part in ("values", "completed", "accepted"):
        value = dump[part]["player_shop"]["value"]
        assert (value["title"], value["seller"]) == ("withheld", "withheld")
        assert value["rows"][0]["name"] == "Leaf"  # the items for sale are kept
    assert dump["withheld"] == ["player_shop.title", "player_shop.seller"]


def test_a_field_nothing_was_read_for_stays_empty():
    shop = PlayerShop(None, None, (), None, None)
    kept = dataclasses.replace(kept_picture(), readings=MappingProxyType({"player_shop": Reading(shop)}))
    value = readings_file(kept, "item", [])["values"]["player_shop"]["value"]
    assert (value["title"], value["seller"]) == (None, None)


def test_what_the_plugins_say_comes_last_with_its_age():
    kept = kept_picture(at=5.0)
    dump = readings_file(kept, "hover", ["player_shop"], {"market_analyzer": {"at": 4.75, "reason": "row_above"}})
    assert list(dump) == FIELDS
    assert dump["plugins"] == {"market_analyzer": {"seconds_old": 0.25, "reason": "row_above"}}
    assert readings_file(kept, "hover", [])["plugins"] == {}


NAME = "Sellername"


@pytest.mark.parametrize("wrong", [NAME, [NAME], {NAME: NAME}, 10 ** 400, float("nan"), None, True, NAME * 20_000, ["1", NAME], [1] * 7, [0], [True]])
def test_nothing_that_a_plugin_made_up_gets_into_a_report(wrong):
    """A seller's name in any field, also one of another kind, is left out, and so is a field that nobody knows."""
    fields = ("at", "reason", "stats_read", "mouse", "page", "rows_in_question", "rows_not_read", "rows_with_text_in_view", "words", "item", "seller", NAME)
    text = json.dumps(readings_file(kept_picture(), "hover", [], {"market_analyzer": dict.fromkeys(fields, wrong)})["plugins"], allow_nan=False)
    assert NAME not in text and text in ('{"market_analyzer": {}}', '{"market_analyzer": {"page": null}}', '{"market_analyzer": {"stats_read": true}}')
    assert readings_file(kept_picture(), "hover", [], {"market_analyzer": wrong})["plugins"] == {"market_analyzer": {}}


def test_the_largest_report_of_a_plugin_is_small():
    most = {"at": -1e9 / 3, "reason": max(REASONS, key=len), "stats_read": False, "mouse": "hand", "page": "bottom",
            **dict.fromkeys(("rows_in_question", "rows_not_read", "rows_with_text_in_view"), [1, 2, 3, 4, 5, 6])}
    said = readings_file(kept_picture(), "hover", [], {"market_analyzer": most})["plugins"]
    assert len(said["market_analyzer"]) == len(most) and len(json.dumps(said)) < 400


def test_every_reason_of_the_market_analyzer_is_known_to_the_report_and_no_other():
    codes = {*under_mouse.WORDS, hovers.KEPT, hovers.ONE_PICTURE, hovers.NO_ROW, hovers.NEVER_SEEN, "needs_no_check", "row_has_its_check"}
    assert codes == REASONS
