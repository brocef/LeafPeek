"""Item icons from a plugin's table to the page's server: the host's view, message and setting, the address on the page, and the commands
that make `ItemIcons` (the item-icons item's criteria 2, 5, 6, 13, 16 and 18). A small server on this computer stands in for OSMS."""

from __future__ import annotations

import json
import time

import pytest
import yaml

import leafpeek
from icon_server import HandClock, icon_server, settled
from leafpeek.engine.inputs import PushInput
from leafpeek.host import web_page
from leafpeek.host.host import STOP_WAIT
from leafpeek.host.item_icons import ADDRESS, ItemIcons
from leafpeek.host.plugins import Drawing
from leafpeek.tools import browser_app, run
from test_web_page import _raw, _until, ask, post

RED, BLUE, NESTED = 2000000, 2000003, 2000001
PLUGIN = '''
from leafpeek.plugin import Cell, Plugin, Section, Table, TableRow

plugin = Plugin()

@plugin.draw
def draw(state):
    return [Table(["Item"], [[Cell("Red Potion", item="Red Potion")], [Cell("Leaf", item="Leaf")],
                             TableRow(["more"], id="more", detail=[Table(["Item"], [[Cell("nested", item=2000001)]])], action=print)]),
            Section("Second", [Table(["Item"], [[Cell("Blue Potion", item="Blue Potion")], ["plain"]])])]

plugin.run()
'''


@pytest.fixture
def server():
    with icon_server() as made:
        yield made


@pytest.fixture
def host(server, tmp_path):
    """A host whose one plugin draws a table of items, with the page's server started; the host itself is not."""
    folder = tmp_path / "more" / "items"
    folder.mkdir(parents=True)
    (folder / "main.py").write_text(PLUGIN, encoding="utf-8")
    (folder / "plugin.yaml").write_text("title: Items\ncommand: [python, main.py]\n", encoding="utf-8")
    icons = ItemIcons(tmp_path / "item-icons", address=server.address, clock=HandClock())
    made = leafpeek.Host(PushInput(), tmp_path / "player", [tmp_path / "more"], icons=icons)
    page = web_page.listen(0)
    web_page.start(page, made)
    made.port = page.server_port
    made.icons = icons
    yield made
    server.gate.set()
    icons.close()
    page.shutdown()
    page.server_close()


@pytest.fixture
def started(host):
    host.start()
    try:
        _until(lambda: table(host))
        yield host
    finally:
        host.stop()


def table(host):
    return next(p for p in host.view()["plugins"] if p["name"] == "items")["panel"]


def want(host, *ids):
    """What a display sends for the items it shows, through the page's server, until the host has taken it."""
    assert post(host.port, json.dumps({"type": "icons", "ids": list(ids)}).encode())[0] == 204
    _until(lambda: host._messages.empty())


def address(host, item_id):
    return f"/item-icons/{item_id}-{host.view()['icons'][str(item_id)]}.png"


def test_the_view_names_the_icons_that_are_ready_and_only_those_shown_are_fetched(started, server):
    cells = [row["cells"][0] for row in table(started)[0]["rows"]]
    assert cells[0]["item"] == RED and "item" not in cells[1]
    assert started.view()["icons"] == {} and server.asked == []  # drawing a table asks for nothing
    want(started, RED, NESTED)  # the page draws one of the two tables, with a row's detail open
    _until(lambda: len(started.view()["icons"]) == 2)
    assert sorted(server.asked) == [RED, NESTED] and set(started.view()["icons"]) == {str(RED), str(NESTED)}
    json.dumps(started.view(), allow_nan=False)


def test_the_view_names_only_icons_of_items_that_are_drawn(started):
    want(started, RED, 2000002)
    _until(lambda: len(started.icons.versions([RED, 2000002])) == 2)
    assert set(started.view()["icons"]) == {str(RED)}


def test_a_drawing_gathers_the_items_of_every_table_once():
    cell = lambda item: {"text": "x", "item": item}  # noqa: E731
    inner = {"type": "table", "columns": [""], "rows": [{"cells": [cell(BLUE)]}]}
    outer = {"type": "table", "columns": ["", ""], "rows": [{"cells": [cell("Red Potion"), cell("Leaf")]}, {"cells": ["x", "y"], "id": "a", "detail": [inner]}]}
    drawing = Drawing.of({"shapes": [], "panel": [{"type": "notice", "text": "n"}, {"type": "section", "title": "S", "parts": [outer]}]})
    assert drawing.items == {RED, BLUE} and "items" not in drawing.to_json()
    assert Drawing.of({"shapes": [], "panel": []}).items == frozenset()


@pytest.mark.parametrize("ids", [None, [], [0], [-1], [1.5], [True], ["2000000"], [None], [2**53], [RED] * 501, {"a": 1}, "2000000", RED])
def test_a_wrong_message_is_refused(host, ids):
    with pytest.raises(ValueError, match="icons needs ids"):
        host.send({"type": "icons", "ids": ids})
    assert host._messages.empty()


def test_the_longest_message_fits_what_the_page_may_send(host):
    status, _, body = post(host.port, json.dumps({"type": "icons", "ids": [9_999_999] * 500}).encode())
    assert (status, body) == (204, b"")


# ------------------------------------------------------------------------------------------------------- nothing waits


def test_nothing_waits_while_every_download_is_held_back(started, server):
    server.gate.clear()
    want(started, RED, BLUE, NESTED)
    server.until(lambda: server.open == 2)
    assert ask(started.port, "/view")[0] == 200 and ask(started.port, f"/item-icons/{RED}-00000000.png")[0] == 404
    assert post(started.port, b'{"type": "text_size", "size": 1.5}')[0] == 204
    _until(lambda: started.view()["settings"]["text_size"] == 1.5)  # the host's own step runs
    begun = time.monotonic()
    started.stop()
    assert time.monotonic() - begun < STOP_WAIT and started.icons._closed and server.open == 2 and server.asked in ([RED, BLUE], [BLUE, RED])
    server.gate.set()


# ------------------------------------------------------------------------------------------------------- the overlay


def test_the_overlay_draws_the_icons_it_asked_for_and_never_waits_for_them(started, server):
    """Criterion 6 for the overlay, and 19 with a real host: only the rows it draws are fetched, not a row's detail, and off empties the places."""
    from leafpeek.host.screen import Screen
    from leafpeek.overlay import Picture

    screen = Screen(started.send, pixels=started.icons.pixels)

    def pictures():
        return [s for s in screen.shapes(started.view()) if isinstance(s, Picture)]

    server.gate.clear()
    assert pictures() == []
    server.until(lambda: server.open == 2)
    assert pictures() == []  # drawn while every download is held back
    server.gate.set()
    _until(lambda: len(pictures()) == 2)
    assert sorted(server.asked) == [RED, BLUE] and [s.pixels is started.icons.pixels(i) for s, i in zip(pictures(), (RED, BLUE))] == [True, True]
    started.send({"type": "setting", "owner": "core", "name": "item_icons", "value": False})
    _until(lambda: started.view()["icons"] is None)
    assert pictures() == []
    started.send({"type": "setting", "owner": "core", "name": "item_icons", "value": True})
    _until(lambda: len(pictures()) == 2)
    assert sorted(server.asked) == [RED, BLUE]


# ------------------------------------------------------------------------------------------------------- the page's address


def test_an_icon_is_served_at_the_address_with_its_version(started, server):
    want(started, RED)
    _until(lambda: started.view()["icons"])
    status, body, headers = ask(started.port, address(started, RED))
    assert (status, headers["Content-Type"]) == (200, "image/png") and body == started.icons.png(RED, started.view()["icons"][str(RED)])
    assert headers["Cache-Control"] == "private, max-age=31536000, immutable" and headers["Cross-Origin-Resource-Policy"] == "same-origin"
    for site, expected in (("same-origin", 200), ("none", 200), ("cross-site", 404), ("same-site", 404), ("anything", 404)):
        status, body, headers = ask(started.port, address(started, RED), **{"Sec-Fetch-Site": site})
        assert (status, bool(body)) == (expected, expected == 200) and headers["Cross-Origin-Resource-Policy"] == "same-origin", site
    assert ask(started.port, address(started, RED), Host="elsewhere.example")[0] == 403


def test_every_other_address_is_not_found_and_none_starts_a_download(started, server):
    want(started, RED)
    _until(lambda: started.view()["icons"])
    version = started.view()["icons"][str(RED)]
    wrong = "0" * 8 if version != "0" * 8 else "1" * 8
    for path in (f"{RED}-{wrong}.png", f"{BLUE}-{version}.png", f"999999999-{version}.png", f"{RED}.png", f"{RED}-.png", f"{RED}-{version}", "",
                 f"{RED}-{version}.webp", f"0{RED}-{version}.png", f"+{RED}-{version}.png", f"{RED}-{version}.png/", f"{RED}-{version}.png?x=1",
                 f"/{RED}-{version}.png", f"%32000000-{version}.png", f"{RED}-{version}.png%00", "../look.json", "%2e%2e/look.json", "..\\look.json",
                 f"../item-icons/{RED}-{version}.png", "9" * 5000 + f"-{version}.png", f"{RED}-{version}{version}.png"):
        assert _raw(started.port, f"/item-icons/{path}") == 404, path
    settled(started.icons)
    assert server.asked == [RED]


# ------------------------------------------------------------------------------------------------------- the setting


def test_off_shows_names_alone_at_once_and_on_again_icons_come(started, server):
    want(started, RED)
    _until(lambda: started.view()["icons"])
    there = address(started, RED)
    [declared] = [d for d in started.view()["declarations"]["core"] if d["name"] == "item_icons"]
    assert declared["type"] == "boolean" and declared["default"] is True and not declared["restart"]
    started.send({"type": "setting", "owner": "core", "name": "item_icons", "value": False})
    _until(lambda: started.view()["icons"] is None)
    want(started, BLUE)
    settled(started.icons)
    assert server.asked == [RED] and ask(started.port, there)[0] == 404
    assert yaml.safe_load(started.settings_file("core").read_text(encoding="utf-8"))["item_icons"] is False
    started.send({"type": "setting", "owner": "core", "name": "item_icons", "value": True})
    _until(lambda: started.view()["icons"] == {str(RED): there[-12:-4]})
    want(started, BLUE)
    _until(lambda: len(started.view()["icons"]) == 2)


def test_a_host_that_starts_with_the_setting_off_fetches_nothing(server, tmp_path):
    (tmp_path / "player/settings").mkdir(parents=True)
    (tmp_path / "player/settings/core.yaml").write_text("item_icons: false\n", encoding="utf-8")
    icons = ItemIcons(tmp_path / "item-icons", address=server.address)
    host = leafpeek.Host(PushInput(), tmp_path / "player", icons=icons)
    icons.want([RED])
    assert host.view()["icons"] is None and not icons._threads


def test_a_host_without_icons_has_no_setting_and_takes_the_message(tmp_path):
    host = leafpeek.Host(PushInput(), tmp_path / "player", local=True)
    host.send({"type": "icons", "ids": [RED]})
    host._handle_messages()
    assert host.view()["icons"] is None and host.icon(RED, "00000000") is None
    assert "item_icons" not in host.view()["settings"] and "item_icons" not in {d["name"] for d in host.view()["declarations"]["core"]}
    with pytest.raises(ValueError):
        host.send({"type": "setting", "owner": "core", "name": "item_icons", "value": False})


def test_the_setting_says_what_the_other_site_sees():
    from leafpeek.host.settings import core_setting

    assert core_setting("item_icons").description == (
        "Whether tables show item icons. Each is downloaded from osmsdataexplorer.com when first shown; that site then sees your internet "
        "address and which icons were asked for. Off: names alone, no downloads.")


# ------------------------------------------------------------------------------------------------------- the commands


def test_both_commands_keep_icons_in_one_folder_of_the_data_folder(tmp_path):
    from leafpeek.frames.clips import Clips

    playing, _, _ = run.build(Clips(PushInput()), False, tmp_path / "leafpeek", tmp_path / "data")
    in_browser = browser_app.host_for(tmp_path / "data", tmp_path / "leafpeek", "127.0.0.1:1")
    for made in (playing, in_browser):
        assert made._icons.folder == tmp_path / "data" / "item-icons" and made._icons._address == ADDRESS
        assert made.view()["icons"] == {} and made.view()["settings"]["item_icons"] is True and not made._icons._threads
    assert not (tmp_path / "data" / "item-icons").exists()
