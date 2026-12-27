"""What a page that runs LeafPeek's reader can hand a plugin to show (docs/plugins.md, "What a page hands a plugin"): it gets there at once, only up to 4,000 bytes, and is written nowhere."""

from __future__ import annotations

import json
import logging

import pytest

import leafpeek
from leafpeek.host import driven
from leafpeek.host.in_browser import BrowserReader

SHOWS = """
from leafpeek.plugin import Plugin, Row
plugin, got = Plugin(), []
@plugin.on_handed
def handed(data):
    got.append(data)
    if data == "break":
        raise ValueError("why")
@plugin.draw
def draw(state):
    return [Row(repr(got[-1])[:200] if got else "nothing", wrap=True), Row(f"{len(got)} times")]
plugin.run()
"""
NONE = """
from leafpeek.plugin import Plugin, Row
plugin = Plugin()
plugin.draw(lambda state: [Row("as before")])
plugin.run()
"""


@pytest.fixture
def make(tmp_path, monkeypatch):
    """A reader as a page has it, whose only plugins are these two."""
    for name, code in {"shows": SHOWS, "takes_nothing": NONE}.items():
        folder = tmp_path / "plugins" / name
        folder.mkdir(parents=True)
        (folder / "main.py").write_text(code, encoding="utf-8")
        (folder / "plugin.yaml").write_text(f"title: {name}\ncommand: [python, main.py]\nevents: []\n", encoding="utf-8")
    monkeypatch.setattr(leafpeek.plugins, "__file__", str(tmp_path / "plugins" / "__init__.py"))
    made, said = [], []

    def make(**more):
        made.append(BrowserReader(str(tmp_path / f"page{len(made)}"), lambda how, line: said.append(line), **more))
        made[-1].said = said
        return made[-1]

    yield make
    for reader in made:
        reader.close()


@pytest.fixture
def reader(make):
    found = make()
    found.step()
    return found


def panel(reader, name="shows"):
    reader.handle()
    found = next(plugin for plugin in reader.host.view()["plugins"] if plugin["name"] == name)
    return ["".join(piece.get("text", "") for piece in part["pieces"]) for part in found["panel"]]


def test_a_plugin_gets_what_it_is_handed_and_draws_it_at_once(reader):
    assert panel(reader)[0] == "nothing"
    given = {"a": [1, None, "ä <b>"], "b": {"c": 1.5}}
    assert reader.hand("shows", json.dumps(given)) is True
    assert panel(reader) == [repr(given), "1 times"]
    assert reader.hand("shows", "null") is True
    assert panel(reader) == ["None", "2 times"]


def test_more_than_4000_bytes_do_not_get_there(reader):
    most = json.dumps("x" * (driven.MOST_HANDED - 2))
    assert len(most) == 4000 and reader.hand("shows", most) is True
    assert reader.hand("shows", most[:-1] + 'x"') is False
    assert reader.hand("shows", json.dumps("ä" * 2000, ensure_ascii=False)) is False  # 4,002 bytes in 2,002 letters
    assert panel(reader)[1] == "1 times"


@pytest.mark.parametrize("plugin, data", [("nobody", "1"), ("shows", "{"), ("shows", ""), ("shows", "[" * 3999)])
def test_what_is_no_json_or_for_no_plugin_is_refused(reader, plugin, data):
    assert reader.hand(plugin, data) is False
    assert panel(reader)[1] == "0 times"


def test_a_plugin_that_does_not_run_gets_nothing_also_not_later(make):
    reader = make(checking=True)
    reader.step()
    assert reader.hand("shows", "1") is False  # no plugin runs before `begin`
    reader.begin()
    assert panel(reader)[1] == "0 times"
    reader.send('{"type": "turn", "plugin": "shows", "on": false}')
    reader.handle()
    assert reader.hand("shows", "1") is False
    reader.send('{"type": "turn", "plugin": "shows", "on": true}')
    reader.handle()
    assert panel(reader)[1] == "0 times"


def test_a_plugin_that_asks_for_nothing_passes_it_over(reader):
    assert reader.hand("takes_nothing", '"MARKER"') is True
    assert panel(reader, "takes_nothing") == ["as before"]


def test_an_error_in_the_plugin_stands_in_its_log_and_it_goes_on(reader):
    reader.hand("shows", '"break"')
    assert reader.hand("shows", "2") is True
    assert panel(reader) == ["2", "2 times"]


def test_leafpeek_writes_it_into_no_log_and_no_file(reader, tmp_path, caplog):
    caplog.set_level(logging.DEBUG)
    for plugin, data in (("shows", '"MARKER"'), ("shows", '{"MARKER'), ("nobody", '"MARKER"'), ("shows", json.dumps("MARKER" * 1000))):
        reader.hand(plugin, data)
        reader.handle()
    assert "MARKER" in panel(reader)[0]
    reader.close()
    assert "MARKER" not in caplog.text and "MARKER" not in "".join(reader.said)
    assert [path for path in (tmp_path / "page0").rglob("*") if path.is_file() and b"MARKER" in path.read_bytes()] == []
