"""Python's side of LeafPeek's reader in a web page, in regular Python with made pictures. The worker around it is tested in web/library/test/reader/,
and both together in tests/test_reader_page_in_browser.py."""

from __future__ import annotations

import json
import logging
import sqlite3
import time
from contextlib import closing

import cv2
import numpy as np
import pytest
from chrome_like import SENDERS
from parts_pictures import READERS, WITH_A_PLAYER_SHOP, scene
from test_showable import INVENTORY, SHOP, a_shop, an_inventory, game

from leafpeek.engine import loop
from leafpeek.host import in_browser
from leafpeek.host.in_browser import BrowserReader

BAR = 56  # rows of a Mac's title bar on a Retina screen
SMALL = np.zeros((48, 64, 3), np.uint8)  # a picture with nothing to read


def rgba(pixels):
    return cv2.cvtColor(pixels, cv2.COLOR_BGR2RGBA)


def shared(**more):
    """A made picture as Chrome on a Mac sends it from a Retina screen, without the title bar."""
    return SENDERS["mac"](scene(WITH_A_PLAYER_SHOP, **more).repeat(2, 0).repeat(2, 1))


def with_a_bar(pixels):
    return np.vstack([np.full((BAR, *pixels.shape[1:]), 225, np.uint8), pixels])


@pytest.fixture
def reader(tmp_path):
    said = []
    made = BrowserReader(str(tmp_path / "page"), lambda how, line: said.append((how, line)))
    made.said = said
    made.shared_from("Google Chrome 159 on MacIntel")
    yield made
    made.close()


def given(reader, pixels):
    height, width = pixels.shape[:2]
    return json.loads(reader.picture(rgba(pixels).tobytes(), width, height))


def test_a_picture_gives_a_view_with_what_was_read(reader):
    found = given(reader, shared())
    view = json.loads(found["view"])
    assert view["values"]["level"]["value"] == 41 and view["scale"] == 2 and "player_shop" in view["areas"]
    assert [plugin["name"] for plugin in view["plugins"] if plugin["on"]] == ["market_analyzer", "party_quester", "progression_tracker"]  # the Debugger is off at first
    assert (found["refused"], found["per_second"]) == (None, 2)


def test_only_what_a_plugin_that_is_on_needs_is_read(reader, monkeypatch):
    """By the same `plugin.yaml` files as on the desktop. Turned on again, the first reading is that of a reader that has just begun."""
    ran = []
    for one in READERS:
        monkeypatch.setattr(one, "read", lambda area, one=one, really=one.read: ran.append(one.panel) or really(area), raising=False)

    def picture():
        ran.clear()
        given(reader, shared())
        return set(ran), {name: (held.value, held.visible) for name, held in reader.host.engine.state.snapshot().items()}, reader.host.view()["not_needed"]

    def turn(plugin, on):
        assert reader.send(json.dumps({"type": "turn", "plugin": plugin, "on": on})) == "null"
        reader.handle()

    everything = {"status_bar", "minimap", "gain_messages", "inventory", "player_shop"}  # those that are open in the picture
    turn("party_quester", False)  # it uses the inventory and the shops too
    panels, first, unread = picture()
    assert (panels, unread) == (everything, [])
    turn("progression_tracker", False)
    panels, values, unread = picture()
    assert (panels, unread) == ({"status_bar", "minimap", "player_shop"}, ["gain_messages", "shop", "inventory"])
    assert first.keys() - values.keys() == {"gain_lines", "gain_unread", "inventory", "inventory_part"}
    assert values == {name: held for name, held in first.items() if name in values}
    turn("progression_tracker", True)
    assert picture() == (everything, first, [])


def test_a_title_bar_moves_the_places_and_changes_no_value(tmp_path):
    """Criterion 8: nothing is cut off a picture."""
    found = []
    for name, pixels in (("without", shared()), ("with", with_a_bar(shared()))):
        reader = BrowserReader(str(tmp_path / name), lambda how, line: None)
        reader.shared_from("Google Chrome 159 on MacIntel")
        given(reader, pixels)
        state = reader.host.engine.state
        found.append(({value: (held.value, held.visible) for value, held in state.snapshot().items()}, {area: (at.x, at.y, at.width, at.height) for area, at in state.areas().items()}))
        reader.close()
    (values, areas), (barred, moved) = found
    assert values == barred and {"level", "map", "inventory", "player_shop"} <= set(values)
    assert moved == {name: (x, y + BAR, width, height) for name, (x, y, width, height) in areas.items()} and len(areas) > 5


def test_the_same_view_is_given_once(reader, monkeypatch):
    now = time.monotonic()
    monkeypatch.setattr(time, "monotonic", lambda: now)  # ages stand still
    reader._frames._clock = time.monotonic
    given(reader, shared())
    json.loads(reader.again())
    assert json.loads(reader.again())["view"] is None and json.loads(reader.step())["view"] is None
    reader.send('{"type": "setting", "owner": "core", "name": "pictures_per_second", "value": 3}')
    assert json.loads(json.loads(reader.step())["view"])["settings"]["pictures_per_second"] == 3 and json.loads(reader.step())["view"] is None


def test_a_picture_sent_again_is_no_new_look_and_none_is_left_after_the_share(reader):
    state = reader.host.engine.state
    given(reader, shared())
    first = state.new_picture_time
    reader.again()
    again = state.picture_time
    assert again > first == state.new_picture_time
    reader.share_over()
    reader.again()
    assert state.picture_time == again
    given(reader, shared())
    reader.shared_from("Google Chrome 159 on Win32")  # another share: the picture before it is not its own
    seen = state.picture_time
    reader.again()
    assert state.picture_time == seen and reader._frames.pictures_from == "windows"


def test_each_share_says_its_kind(reader):
    """"The game's place", criterion 1: the kind goes into the view with the share, and a share that says none has none left from the one before."""
    def kind():
        return reader.host.view()["share"]

    assert kind() == {"surface": "unknown"}  # the fixture's page did not say
    for said, surface in (("window", "window"), ("monitor", "monitor"), ("browser", "browser"), ("application", "unknown")):
        reader.shared_from("Google Chrome 159 on Win32", said)
        given(reader, SMALL)
        assert kind() == {"surface": surface}
    reader.shared_from("Google Chrome 159 on Win32", "window")
    assert json.loads(given(reader, shared())["view"])["share"] == {"surface": "window"}
    reader.shared_from("Google Chrome 159 on Win32")
    given(reader, SMALL)
    assert kind() == {"surface": "unknown"}


def test_a_new_share_has_its_kind_in_the_view_once_a_picture_of_it_is_read(reader):
    """Until then the view still holds the areas of the share before it, which say nothing of where the game is in this one."""
    reader.shared_from("Google Chrome 159 on Win32", "monitor")
    before = json.loads(given(reader, shared())["view"])
    reader.shared_from("Google Chrome 159 on Win32", "window")
    reader.step()
    view = reader.host.view()
    assert view["areas"] == before["areas"] != {} and view["share"] == before["share"] == {"surface": "monitor"}
    assert json.loads(given(reader, shared())["view"])["share"] == {"surface": "window"}


def test_a_picture_that_is_too_large_is_refused_with_its_size_and_the_next_one_is_read(reader, monkeypatch):
    monkeypatch.setattr("leafpeek.engine.inputs.LARGEST", 1000)
    assert given(reader, shared())["refused"].startswith("LeafPeek did not take a picture of 2560 × 1440: ")
    monkeypatch.undo()
    found = given(reader, shared())
    assert found["refused"] is None and json.loads(found["view"])["values"]["level"]["value"] == 41


def test_a_message_is_taken_or_refused_with_the_host_s_reason_and_a_setting_holds_after_the_next_step(reader):
    reader.step()
    assert json.loads(reader.send('{"type": "setting", "owner": "core", "name": "pictures_per_second", "value": 9}')) == \
        "core's pictures_per_second must be a whole number from 1 to 5, not 9"
    assert reader.send('{"type": "setting", "owner": "core", "name": "pictures_per_second", "value": 5}') == "null"
    assert json.loads(reader.step())["per_second"] == 5


def test_each_line_of_the_core_reaches_the_right_function_of_the_console_once(reader, capfd):
    """Criterion 11."""
    for level, text in ((logging.INFO, "all is well"), (logging.WARNING, "look here"), (logging.ERROR, "it broke"), (logging.DEBUG, "nobody asked")):
        logging.getLogger("leafpeek").log(level, text)
    assert [(how, line.rsplit(": ", 1)[1]) for how, line in reader.said[-3:]] == [("log", "all is well"), ("warn", "look here"), ("error", "it broke")]
    assert capfd.readouterr().err == ""


def test_what_is_logged_while_the_host_is_made_reaches_the_console_and_nothing_does_after_the_end(tmp_path):
    settings = tmp_path / "settings"
    settings.mkdir()
    (settings / "core.yaml").write_text("pictures_per_second: 9\n", encoding="utf-8")
    said = []
    made = BrowserReader(str(tmp_path), lambda how, line: said.append((how, line)))
    assert [how for how, line in said if "pictures_per_second must be" in line] == ["warn"]
    made.close()
    count = len(said)
    logging.getLogger("leafpeek").error("after the end")
    assert len(said) == count and not any(isinstance(handler, in_browser.ToConsole) for handler in logging.getLogger().handlers)


def test_an_error_while_a_picture_is_read_is_told_and_the_next_picture_takes_it_away(reader, monkeypatch):
    """The engine catches it, so that one bad picture does not end LeafPeek. The page has to learn of it all the same."""
    real = loop.analyse
    monkeypatch.setattr(loop, "analyse", lambda *_: (_ for _ in ()).throw(ValueError("no such letter")))
    assert given(reader, shared())["error"] == "ValueError: no such letter"
    assert json.loads(reader.again())["error"] == "ValueError: no such letter"
    assert [how for how, line in reader.said if "could not handle a picture" in line] == ["error"]
    assert json.loads(reader.step())["error"] is None  # nothing was read
    monkeypatch.setattr(loop, "analyse", real)
    found = given(reader, shared())
    assert found["error"] is None and json.loads(found["view"])["values"]["level"]["value"] == 41


def test_a_reader_that_checks_reads_and_starts_no_plugin_until_begin(tmp_path):
    reader = BrowserReader(str(tmp_path / "page"), lambda how, line: None, True)
    reader.shared_from("Google Chrome 159 on MacIntel")
    view = json.loads(given(reader, shared())["view"])
    assert view["values"]["level"]["value"] == 41 and not any(plugin["on"] or plugin["panel"] for plugin in view["plugins"])
    begun = json.loads(json.loads(reader.begin())["view"])
    assert [plugin["name"] for plugin in begun["plugins"] if plugin["on"]] == ["market_analyzer", "party_quester", "progression_tracker"]
    assert begun["reading"]["state"] == "reading"  # it looked for no picture, so it does not say that they stopped
    with pytest.raises(ValueError, match="not checking"):
        reader.begin()
    reader.close()


def test_a_page_s_files_from_before_turn_the_debugger_off_once_and_it_stays_on_when_turned_on_again(tmp_path):
    """A browser keeps the files themselves (web/library/src/reader/keeping.ts), so they hold LeafPeek's comments too."""
    file = tmp_path / "page/settings/plugins/debugger.yaml"
    file.parent.mkdir(parents=True)
    file.write_text("# Whether LeafPeek starts this plugin. (true or false; default: true)\nstarted: true\n", encoding="utf-8")

    def visit(*messages):
        reader = BrowserReader(str(tmp_path / "page"), lambda how, line: None)
        for message in messages:
            assert reader.send(json.dumps(message)) == "null"
        reader.handle()
        on = [plugin["name"] for plugin in reader.host.view()["plugins"] if plugin["on"]]
        reader.close()
        return on

    assert visit() == ["market_analyzer", "party_quester", "progression_tracker"]
    assert file.read_text(encoding="utf-8") == "# Whether LeafPeek starts this plugin. (true or false; default: false)\nstarted: false\n"
    assert "debugger" in visit({"type": "turn", "plugin": "debugger", "on": True})
    assert "debugger" in visit() and "debugger" in visit()


def test_a_reader_that_does_not_check_cannot_begin(reader):
    with pytest.raises(ValueError, match="not checking"):
        reader.begin()


def test_the_map_is_in_the_values_as_text(reader):
    view = json.loads(given(reader, shared())["view"])
    assert view["values"]["map"] == {"value": reader.host.engine.state.snapshot()["map"].value.name, "age": None}
    assert isinstance(view["values"]["map"]["value"], str) and view["values"]["map"]["value"]


def test_a_click_after_a_long_reading_does_not_say_that_the_pictures_stopped(reader):
    now = [time.monotonic()]
    reader._frames._clock = lambda: now[0]
    given(reader, shared())
    now[0] += 10  # the reading took so long
    assert reader.send('{"type": "setting", "owner": "core", "name": "pictures_per_second", "value": 3}') == "null"
    view = json.loads(json.loads(reader.handle())["view"])
    assert view["settings"]["pictures_per_second"] == 3 and view["reading"]["state"] == "reading" and view["values"]["level"]["age"] is None
    reader.step()
    assert reader.host.view()["reading"]["state"] == "no_picture"  # a step that looks for one does say so


def test_a_refused_picture_is_not_followed_by_the_one_before_it(reader, monkeypatch):
    given(reader, shared())
    seen = reader.host.engine.state.picture_time
    monkeypatch.setattr("leafpeek.engine.inputs.LARGEST", 1000)
    given(reader, shared())
    monkeypatch.undo()
    reader.again()
    assert reader.host.engine.state.picture_time == seen


def shown(reader):
    return json.loads(reader.showable())


def test_the_parts_that_may_be_shown_are_those_of_the_last_picture(reader):
    """The places themselves are tested in tests/test_showable.py."""
    assert shown(reader) is None  # before the first picture
    given(reader, shared())
    first = shown(reader)
    assert first["cover"] == [120, 120, 120] and [506, 1392, 54, 26] in first["shown"] and len(first["shown"]) > 10 and first["hidden"]
    reader.again()
    assert shown(reader) == first
    given(reader, shared(shop_at=(300, 60)))
    assert [820, 384, 28, 36] in shown(reader)["shown"] and [820, 384, 28, 36] not in first["shown"]
    given(reader, SMALL)
    assert shown(reader)["shown"] == []
    reader.share_over()
    assert shown(reader) is None


def test_what_may_be_shown_is_the_same_whether_a_plugin_needs_the_shop_or_not(reader, monkeypatch):
    """With the Market Analyzer off nobody needs a player's shop, so LeafPeek does not read it. Its names have to be covered all the same."""
    ran = []
    shop = next(one for one in READERS if one.panel == "player_shop")
    monkeypatch.setattr(shop, "read", lambda area, really=shop.read: ran.append(True) or really(area), raising=False)
    found = []
    for on in (True, False, True):
        assert reader.send(json.dumps({"type": "turn", "plugin": "market_analyzer", "on": on})) == "null"
        reader.handle()
        ran.clear()
        given(reader, SENDERS["mac"](game((a_shop(), SHOP), (an_inventory(), INVENTORY)).repeat(2, 0).repeat(2, 1)))
        assert bool(ran) == on and ("player_shop" in reader.host.view()["not_needed"]) == (not on)
        found.append(shown(reader))
    assert found[0] == found[1] == found[2]
    rows = [part for part in found[0]["shown"] if part[2] == 402]
    assert len(rows) == 6 and len(found[0]["hidden"]) > 3


def test_after_an_error_nothing_may_be_shown_until_a_picture_is_read_well(reader, monkeypatch):
    """The engine then still has the places of the picture before, and the new one could have its names elsewhere."""
    given(reader, shared())
    real = loop.analyse
    monkeypatch.setattr(loop, "analyse", lambda *_: (_ for _ in ()).throw(ValueError("no such letter")))
    given(reader, shared(shop_at=(300, 60)))
    assert shown(reader) is None
    reader.again()
    assert shown(reader) is None
    monkeypatch.setattr(loop, "analyse", real)
    reader.step()  # a step without a picture reads nothing, so it changes nothing here
    assert shown(reader) is None
    given(reader, shared(shop_at=(300, 60)))
    assert [820, 384, 28, 36] in shown(reader)["shown"]


def test_after_a_refused_picture_nothing_may_be_shown(reader, monkeypatch):
    given(reader, shared())
    monkeypatch.setattr("leafpeek.engine.inputs.LARGEST", 1000)
    assert given(reader, shared())["refused"]
    assert shown(reader) is None


@pytest.mark.parametrize("breaks", [("leafpeek.builtin.inventory.InventoryWindow.locate", lambda self, pixels: 1 / 0), ("leafpeek.host.showable._descriptions", lambda whole: 1 / 0)],
                         ids=["a panel's search", "anything else"])
def test_when_a_search_fails_nothing_may_be_shown(reader, monkeypatch, breaks):
    given(reader, shared())
    assert shown(reader) is not None
    monkeypatch.setattr(*breaks)
    given(reader, shared())
    assert shown(reader) is None


def test_no_plugin_leaves_a_transaction_open_between_two_steps(reader, tmp_path, monkeypatch):
    """A browser keeps the files as they are between two steps. SQLite's journal is there only while a transaction is open, over a visit to a shop and a whole session here."""
    folder, now, real = tmp_path / "page", [0.0], (time.monotonic(), time.time())
    monkeypatch.setattr(time, "monotonic", lambda: real[0] + now[0])
    monkeypatch.setattr(time, "time", lambda: real[1] + now[0])
    reader._frames._clock = time.monotonic
    database = folder / "plugin-data/market_analyzer/scans.sqlite3"
    click = '{{"type": "click", "plugin": "progression_tracker", "id": "{}"}}'.format
    without = SENDERS["mac"](scene(("status_bar", "gain_messages", "minimap"), exp="245,113[75.60%]").repeat(2, 0).repeat(2, 1))
    seen = lambda pixels: given(reader, pixels)  # noqa: E731
    steps = [lambda: seen(shared()), lambda: seen(shared()), lambda: reader.send(click("Start session")), reader.handle, lambda: seen(shared(exp="245,013[75.56%]")), reader.again,
             *[lambda: seen(without)] * 4, lambda: reader.send(click("End")), reader.handle, reader.step, reader.close]
    written = []
    for step in steps:
        now[0] += 3
        step()
        if step != reader.close and database.exists():
            written.append(database.stat().st_mtime_ns)
        left = [path.name for path in folder.rglob("*") if path.name.endswith(("-journal", "-wal", "-shm"))]
        assert left == []
    assert len(set(written)) > 1  # the visit was written between two steps, and not only at the end
    with closing(sqlite3.connect(database)) as visits:
        assert visits.execute("select finished from visits").fetchall() == [(1,)]
    assert any((folder / "plugin-data/progression_tracker").iterdir())
