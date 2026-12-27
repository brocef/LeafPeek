"""A player's visit to a host that is driven step by step, with LeafPeek's three plugins and a check after everything they do.

Used by tests/test_driven_host.py, and by hand in the Python that a browser runs, so pytest is not needed here. Every seller and item is
made up. The caller gives the pictures: a status bar at level 40, and one at level 41."""

from __future__ import annotations

import json
import time
from collections import Counter
from pathlib import Path

import numpy as np

from debugger_on import debugger_on
from leafpeek.engine.inputs import PushInput
from leafpeek.host.driven import DrivenHost
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Row, Visit

NAMES = ["debugger", "market_analyzer", "party_quester", "progression_tracker"]  # the plugins that are on


def plugin(host, name):
    return next(p for p in host.view()["plugins"] if p["name"] == name)


def buttons(shown):
    return [piece["button"] for part in shown["panel"] if part["type"] == "row" for piece in part["pieces"] if "button" in piece]


def tables(parts):
    """Every table in these parts, also inside sections, by its id."""
    found = {}
    for part in parts or ():
        if part["type"] == "table":
            found[part.get("id")] = part
        found.update(tables(part.get("parts")))
    return found


def shows_exp(host):
    """Whether the Debugger writes the EXP beside it."""
    return bool(exp_sizes(host))


def exp_sizes(host):
    """How large the Debugger writes the EXP."""
    return [shape["size"] for shape in plugin(host, "debugger")["shapes"] if "75.53%" in shape.get("text", "")]


def all_run(host):
    return [(p["name"], p["problem"]) for p in host.view()["plugins"] if p["on"]] == [(name, "") for name in NAMES] \
        and all(p._process is not None and p._process.running for p in host._plugins.all if p.on)


def walk(folder: Path, level_40: np.ndarray, level_41: np.ndarray) -> DrivenHost:
    """The whole visit, from checking to the end. Every step after `begin` must leave no journal of a database behind."""
    database = folder / "plugin-data" / "market_analyzer" / "scans.sqlite3"
    database.parent.mkdir(parents=True)
    store, now = Store(database), time.time()
    rows = Counter({Row(f"Pebble {number}", None, "Etc", 100 + number, 1, 1, False): 1 for number in range(120)})
    store.write(Visit("Seller A", "Made-up wares", None, None, None, now - 60, now - 50, rows), True, [], {})
    store.close()

    debugger_on(folder)
    frames = PushInput(most_waiting=1)
    host = DrivenHost(frames, folder, checking=True)

    def step(picture=None):
        if picture is not None:
            frames.submit(picture)
        host.step()
        assert not [p.name for p in database.parent.iterdir() if p.name.endswith(("-journal", "-wal"))]

    host.start()
    assert host.view()["picture"] is None
    step(level_40)
    assert host.view()["picture"] == (level_40.shape[1], level_40.shape[0]) and host.view()["values"]["level"]["value"] == 40
    assert not any(p["on"] or p["panel"] for p in host.view()["plugins"])  # checking: no plugin runs
    host.begin()
    step()
    assert all_run(host) and buttons(plugin(host, "progression_tracker")) == ["Start session"]
    step(level_41)
    step(level_41)
    assert host.view()["values"]["level"]["value"] == 41 and shows_exp(host)

    host.send({"type": "click", "plugin": "progression_tracker", "id": "Start session"})  # answered by a step without a picture
    assert buttons(plugin(host, "progression_tracker")) == ["Start session"]
    step()
    assert buttons(plugin(host, "progression_tracker")) == ["Pause", "End", "Not now"] and plugin(host, "progression_tracker")["data"]["status"] == "running"

    first = tables(plugin(host, "market_analyzer")["web_panel"])["newest"]
    host.send({"type": "page", "plugin": "market_analyzer", "id": "newest", "offset": len(first["rows"])})
    step()
    second = tables(plugin(host, "market_analyzer")["web_panel"])["newest"]
    assert first["offset"] == 0 and second["offset"] == len(first["rows"]) and first["rows"] != second["rows"]
    host.send({"type": "input", "plugin": "market_analyzer", "id": "search", "text": "Pebble 77"})
    assert "Pebble 77" not in [part.get("value") for part in plugin(host, "market_analyzer")["web_panel"]]
    step()
    assert "Pebble 77" in [part.get("value") for part in plugin(host, "market_analyzer")["web_panel"]]

    host.send({"type": "turn", "plugin": "debugger", "on": False})
    step(level_41)
    assert not plugin(host, "debugger")["on"] and not plugin(host, "debugger")["shapes"]
    host.send({"type": "turn", "plugin": "debugger", "on": True})
    step()
    assert all_run(host) and shows_exp(host)

    (before,) = exp_sizes(host)
    host.send({"type": "text_size", "size": 2})
    host.send({"type": "setting", "owner": "market_analyzer", "name": "good_deal_percent", "value": -20})
    step(level_41)
    assert exp_sizes(host) == [2 * before] and "good_deal_percent: -20" in host.settings_file("market_analyzer").read_text(encoding="utf-8")

    tries = []

    def refuse(source, target):
        tries.append(target)
        raise PermissionError(13, "another program has it open")

    host._files["market_analyzer"]._replace = refuse
    host.send({"type": "setting", "owner": "market_analyzer", "name": "lookback_days", "value": 3})
    step()
    assert len(tries) == 3 and plugin(host, "market_analyzer")["settings"]["lookback_days"] == 3
    assert host.view()["unsaved"] == {"market_analyzer": ["lookback_days"]} and "could not be saved" in host.view()["notice"]

    assert all_run(host)
    host.stop()
    kept = json.loads((folder / "plugin-data" / "progression_tracker" / "current.json").read_text(encoding="utf-8"))
    assert kept["exp"] == 0 and kept["mesos"] == 0 and kept["started"]
    core = (folder / "logs" / "core.log").read_text(encoding="utf-8").splitlines()
    odd = [line for line in core if " INFO " not in line]
    assert len(odd) == 2 and all("settings/plugins/market_analyzer.yaml could not be saved" in line for line in odd), odd
    assert "not saved: lookback_days" in odd[1]  # the last try, at the stop
    assert core[-1].endswith("LeafPeek shut down")
    for name in NAMES:
        lines = (folder / "logs" / "plugins" / f"{name}.log").read_text(encoding="utf-8").splitlines()
        assert all(" LeafPeek: " in line for line in lines) and lines[-1].endswith("LeafPeek: ended (shut down)"), lines
    return host


DAMAGED = {"items/seen.json": '{"names": {"Half', "settings/core.yaml": "a: [", "plugin-data/progression_tracker/current.json": "{",
           "plugin-data/market_analyzer/scans.sqlite3": "These are not the bytes of a database, only words written where one was expected."}


def damaged(folder: Path, picture: np.ndarray) -> list[str]:
    """A visit that finds all four kinds of file damaged. Each is kept, and a new one begun. The names of the kept ones."""
    for name, text in DAMAGED.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    debugger_on(folder)
    frames = PushInput(most_waiting=1)
    host = DrivenHost(frames, folder)
    host.start()
    frames.submit(picture)
    host.step()
    host.send({"type": "setting", "owner": "core", "name": "font_set", "value": "windows"})
    host.send({"type": "click", "plugin": "progression_tracker", "id": "Start session"})
    host.step()
    assert all_run(host) and buttons(plugin(host, "progression_tracker")) == ["Pause", "End", "Not now"]
    host.stop()
    kept = [next(p for p in folder.rglob("*") if p.is_file() and p.name != Path(name).name and p.read_bytes() == text.encode()) for name, text in DAMAGED.items()]
    assert "font_set: windows" in (folder / "settings" / "core.yaml").read_text(encoding="utf-8")
    json.loads((folder / "plugin-data" / "progression_tracker" / "current.json").read_text(encoding="utf-8"))
    store = Store(folder / "plugin-data" / "market_analyzer" / "scans.sqlite3")
    assert store.counts() == (0, 0)
    store.close()
    return [p.relative_to(folder).as_posix() for p in kept]
