"""The cases of the commands' answer book (tools/answers_commands.py, which describes their form)."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import answers_market
from leafpeek.frames import pictures
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Row, Visit

ROOT = Path(__file__).resolve().parents[1]
PICTURES = "rust/books/pictures/"
BARS = [f"{PICTURES}bar-texts-{name}-own-windows.png" for name in ("002", "005", "012", "014", "016")]
LEVELS = [f"{PICTURES}bar-level-{name}-own-windows.png" for name in ("000", "001")]
NOTHING = PICTURES + "none-063-own-mac.png"
NOW = 1_800_000_000.0
DATABASE = "data/plugin-data/market_analyzer/scans.sqlite3"
PRICES = {"Overall Armor LUK Scroll: Greater": 49_000, "Overall Armor LUK Scroll: Intermediate": 675_700, "Overall Armor LUK Scroll: Lesser": 70_000,
          "Overall Armor DEX Scroll: Greater": 27_000, "Overall Armor DEX Scroll: Intermediate": 420_000, "Overall Armor DEX Scroll: Lesser": 65_000, "Blue Avenger": 12_000}
ASK = ["price", "Blue Avenger", "--stats", "LUK+10", "DEX+3"]

Case = dict[str, Any]


def _header(**more: Any) -> dict[str, Any]:
    return {"type": "header", "format": 1, "created": "2026-12-20T18:00:00+01:00", "clock": "monotonic", "leafpeek": "0.2.0", "platform": "made", "os": "made", "notes": ""} | more


def _window(kind: str, at: float, size: tuple[int, int] = (1366, 768), **more: Any) -> dict[str, Any]:
    return {"type": kind, "t": at, "window": 7, "geometry": {"x": 100, "y": 50, "width": size[0], "height": size[1]}, "drawing": {"width": size[0], "height": size[1]}} | more


def recording(name: str, entries: list[Any], header: dict[str, Any] | None = None, root: str = "data/recordings/") -> dict[str, Any]:
    """The files of a recording. An entry (time, picture) is a frame with this picture of the repository; (time, reason) of a time without one."""
    lines, files = [_header() if header is None else header], {}
    for entry in entries:
        if isinstance(entry, dict):
            lines.append(entry)
        elif entry[1].endswith(".png"):
            file = f"frames/{len(files) + 1:06d}.png"
            files[f"{root}{name}/{file}"] = {"picture": entry[1]}
            lines.append(_window("frame", entry[0], pictures.read(ROOT / entry[1]).shape[1::-1], format="png", file=file))
        else:
            lines.append({"type": "capture_failure", "t": entry[0], "reason": entry[1], "detail": ""})
    return {f"{root}{name}/recording.jsonl": {"text": "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines)}, **files}


def shops(prices: dict[str, int], sellers: tuple[str, ...] = ("Shop A", "Shop B", "Shop C"), worlds: tuple[str | None, ...] = (None,), at: float = NOW - 60) -> dict[str, Any]:
    """A Market Analyzer's database in which each of these sellers lists every item at its price, in every one of the worlds."""
    store = Store(":memory:")
    for number, world in enumerate(worlds):
        for seller in sellers:
            rows = Counter({Row(name, None, "Equip" if name == "Blue Avenger" else "Use", price * (number + 1), 1, 1, False): 1 for name, price in prices.items()})
            store.write(Visit(seller, "Made-up wares", world, None, None, at + number, at + number, rows), True, [], {})
    found = answers_market.before_opening(store._db)
    store.close()
    assert found is not None
    return {DATABASE: {"database": found}}


def _top() -> Iterator[Case]:
    for name, words in (("no command", []), ("help", ["--help"]), ("version", ["--version"]), ("an unknown command", ["fly"]), ("an unknown option", ["--fly"])):
        yield {"case": name, "command": words}
    for command in ("run", "overlay", "doctor", "items", "price", "host-process", "read", "events", "record", "recording", "check-rules", "browser-share", "browser-app"):
        yield {"case": f"help of {command}", "command": [command, "--help"]}
        yield {"case": f"an unknown option of {command}", "command": [command, "--fly"]}


def _items() -> Iterator[Case]:
    yield {"case": "items, nothing seen", "command": ["items"]}
    for text in ("Blue Avenger", "blue moon", "HENESYS", "Il", "lI", "é", "’", "'", "no such thing at all", " ", "Scroll for Cape", "(", ".*"):
        yield {"case": f"items, find {text!r}", "command": ["items", "--find", text]}
    yield {"case": "items, find an empty text", "command": ["items", "--find", ""]}
    yield {"case": "items, find without a text", "command": ["items", "--find"]}


def _price() -> Iterator[Case]:
    known = {"files": shops(PRICES), "now": NOW}
    yield {"case": "price", "command": [*ASK, "--asking", "3999999"], **known}
    for name, more in (("no asking price", []), ("an asking price with commas", ["--asking", "3,999,999"]), ("a good deal", ["--asking", "100000"]), ("a fair price", ["--asking", "2160000"]), ("exactly the good limit", ["--asking", "1946370"]),
                       ("other limits", ["--asking", "2500000", "--good", "10", "--bad", "50"]), ("slots left", ["--slots-left", "2"]), ("all slots left", ["--slots-left", "10"]),
                       ("too many slots left", ["--slots-left", "11"]), ("fewer than none left", ["--slots-left", "-1"]), ("limits the wrong way round", ["--good", "10", "--bad", "10"]),
                       ("another gender", ["--gender", "M"]), ("its gender", ["--gender", "F"]), ("no gender", ["--gender", "X"]), ("an unknown ID", ["--id", "1"]),
                       ("one day", ["--days", "1"]), ("no days", ["--days", "0"]), ("an asking price that is no number", ["--asking", "much"])):
        yield {"case": f"price, {name}", "command": [*ASK, *more], **known}
    for stats in (["LUK+0"], ["LUK-3"], ["LUK"], ["+3"], ["Luck+3"], ["luk+10", "dex+3"], ["WeaponDef+5"], ["weapon def.+5"], ["WATT+2"], ["MATT+2"], ["LUK+10", "LUK+3"], ["LUK+500"], ["LUK+1"],
                  ["STR+1", "DEX+1", "INT+1", "LUK+1", "HP+10"], ["MaxHP+10"], ["Speed+1"]):
        yield {"case": f"price, stats {' '.join(stats)}", "command": ["price", "Blue Avenger", "--stats", *stats], **known}
    for item in ("blue avenger", "Blue Avengers", "Opal", "War Bow", "Blue Moon", "Overall Armor LUK Scroll: Greater", ""):
        yield {"case": f"price of {item!r}", "command": ["price", item, "--stats", "LUK+10"], **known}
    yield {"case": "price without stats", "command": ["price", "Blue Avenger"], **known}
    yield {"case": "price, a scroll's price missing", "command": ASK, "files": shops({k: v for k, v in PRICES.items() if "DEX" not in k}), "now": NOW}
    yield {"case": "price, the clean one's price missing", "command": ASK, "files": shops({k: v for k, v in PRICES.items() if k != "Blue Avenger"}), "now": NOW}
    yield {"case": "price, two shops only", "command": ASK, "files": shops(PRICES, ("Shop A", "Shop B")), "now": NOW}
    yield {"case": "price, scans of eight days ago", "command": ASK, "files": shops(PRICES, at=NOW - 8 * 86_400), "now": NOW}
    yield {"case": "price, scans of eight days ago, of the last nine", "command": [*ASK, "--days", "9"], "files": shops(PRICES, at=NOW - 8 * 86_400), "now": NOW}
    yield {"case": "price, one known world", "command": ASK, "files": shops(PRICES, worlds=("Windia",)), "now": NOW}
    yield {"case": "price, two worlds", "command": ASK, "files": shops(PRICES, worlds=("Windia", "Zenith")), "now": NOW}
    yield {"case": "price, nothing recorded", "command": ASK, "now": NOW}
    yield {"case": "price, a damaged database", "command": ASK, "files": {DATABASE: {"text": "this is no database, and is long enough to be read as one " * 20}}, "now": NOW}
    yield {"case": "price, an empty file", "command": ASK, "files": {DATABASE: {"text": ""}}, "now": NOW}
    yield {"case": "price, a folder in the database's place", "command": ASK, "files": {DATABASE: {"folder": True}}, "now": NOW}
    elsewhere = {name.replace("data/", "work/other/", 1): what for name, what in shops(PRICES).items()}
    yield {"case": "price, another data folder", "command": [*ASK, "--data", "{folder}/work/other"], "files": elsewhere, "now": NOW}
    yield {"case": "price, a data folder in the settings that is not a whole path", "command": ASK, "now": NOW, "files": {**elsewhere, "data/settings/core.yaml": {"text": "data_folder: other\n"}}}
    yield {"case": "price, the data folder of the settings", "command": ASK, "now": NOW, "files": {**elsewhere, "data/settings/core.yaml": {"text": "data_folder: '{folder}/work/other'\n"}}}


def _following() -> Iterator[Case]:
    seen = [_window("window_found", 0.0), (0.0, LEVELS[0]), (0.25, LEVELS[0]), (0.5, LEVELS[1]), (0.75, LEVELS[1]), (1.0, NOTHING), (1.25, NOTHING), (1.5, "minimized"), (1.75, "minimized"),
            (2.0, BARS[0]), (2.25, BARS[0]), (2.5, BARS[3]), (2.75, BARS[3]), (3.0, BARS[4]), (9.0, BARS[4]), _window("window_lost", 9.25), (9.5, "window_gone"), {"type": "note", "t": 9.75, "text": "a note"}]
    files = recording("seen", seen)
    for command in ("read", "events"):
        for letters in (None, "auto", "crossover", "windows", "greek"):
            yield {"case": f"{command} of a recording, letters {letters}", "command": [command, "seen", *([] if letters is None else ["--font-set", letters])], "files": files}
        yield {"case": f"{command} of a recording, letters by the settings", "command": [command, "seen"], "files": {**files, "data/settings/core.yaml": {"text": "font_set: windows\n"}}}
        yield {"case": f"{command} of a recording, letters that are unknown in the settings", "command": [command, "seen"], "files": {**files, "data/settings/core.yaml": {"text": "font_set: greek\n"}}}
        yield {"case": f"{command} of a recording by its path", "command": [command, "{folder}/work/here"], "files": recording("here", seen[:4], root="work/")}
        yield {"case": f"{command} of a recording that is not there", "command": [command, "nowhere"]}
        yield {"case": f"{command} of a recording without a picture's file", "command": [command, "seen"], "files": {k: v for k, v in files.items() if not k.endswith("000003.png")}}
        yield {"case": f"{command} of an empty recording", "command": [command, "empty"], "files": recording("empty", [])}
        yield {"case": f"{command} of a file that is no recording", "command": [command, "bad"], "files": {"data/recordings/bad/recording.jsonl": {"text": "no JSON\n"}}}
        yield {"case": f"{command} of a recording of a later format", "command": [command, "late"], "files": recording("late", seen[:4], _header(format=99))}
        shown = [{"picture": one} for one in (LEVELS[0], LEVELS[0], LEVELS[1], NOTHING, BARS[0], BARS[3])]
        yield {"case": f"{command} of the game", "command": [command, "--duration", "2", "--font-set", "windows"], "game": {"script": [*shown, "minimized", "minimized", "gone", LEVELS and shown[0]]}}
        yield {"case": f"{command} of the game, stopped", "command": [command, "--font-set", "windows"], "game": {"script": [shown[0], "stop"]}}
        yield {"case": f"{command} without a game", "command": [command, "--duration", "1"], "game": {"present": False}}
        yield {"case": f"{command} for no time", "command": [command, "--duration", "0"], "game": {}}
        yield {"case": f"{command} for a time that is no number", "command": [command, "--duration", "long"], "game": {}}


def _record() -> Iterator[Case]:
    yield {"case": "record", "command": ["record", "new", "--duration", "2"], "game": {}}
    yield {"case": "record, with a note at its head, and typed ones", "command": ["record", "new", "--duration", "1", "--note", "Made up, with é"], "typed": ["jumped", "  ", " off the ledge "], "game": {}}
    yield {"case": "record while things happen", "command": ["record", "new", "--duration", "4"], "game": {"script": ["frame", "minimized", "minimized", [40, 30], "frame", "gone", "frame"]}}
    yield {"case": "record until it is stopped", "command": ["record", "new"], "game": {"script": ["frame", "frame", "stop"]}}
    yield {"case": "record without a game", "command": ["record", "new", "--duration", "1.5"], "game": {"present": False}}
    yield {"case": "record without permission", "command": ["record", "new"], "game": {"permitted": False}}
    yield {"case": "record to a path", "command": ["record", "{folder}/work/here", "--duration", "0.5"], "game": {}}
    yield {"case": "record to a name that is taken", "command": ["record", "seen", "--duration", "1"], "game": {}, "files": recording("seen", [])}
    for rate in ("1", "2.5", "10"):
        yield {"case": f"record at {rate} a second", "command": ["record", "new", "--duration", "1", "--rate", rate], "game": {}}
    yield {"case": "record without a name", "command": ["record"], "game": {}}


def _doctor() -> Iterator[Case]:
    yield {"case": "doctor", "command": ["doctor"], "game": {}}
    yield {"case": "doctor without permission", "command": ["doctor"], "game": {"permitted": False}}
    yield {"case": "doctor without a game", "command": ["doctor"], "game": {"present": False}}
    yield {"case": "doctor, the window minimized", "command": ["doctor"], "game": {"script": ["minimized"]}}
    yield {"case": "doctor, the picture has another size", "command": ["doctor"], "game": {"script": [[40, 30]]}}
    yield {"case": "doctor, saved", "command": ["doctor", "--save", "looked"], "game": {}}
    yield {"case": "doctor, saved under a name that is taken", "command": ["doctor", "--save", "seen"], "game": {}, "files": recording("seen", [])}
    for letters in ("auto", "crossover", "windows"):
        yield {"case": f"doctor, letters {letters}", "command": ["doctor", "--font-set", letters], "game": {}}


def _recording() -> Iterator[Case]:
    body = [_window("window_found", 0.0), (0.5, LEVELS[0]), (1.0, LEVELS[1]), (1.5, "minimized"), (1.75, "minimized"), {"type": "note", "t": 1.8, "text": "a note with é"}, (2.0, LEVELS[1]),
            (2.5, "timed_out"), (3.0, BARS[0]), _window("window_lost", 3.5)]
    steps = [{"type": "step", "t": 0.1, "id": "one", "attempt": 1}, (0.5, LEVELS[0]), {"type": "step_end", "t": 0.6, "id": "one", "attempt": 1, "discarded": True}, {"type": "step", "t": 0.7, "id": "one", "attempt": 2},
             (0.8, LEVELS[0]), {"type": "step_end", "t": 0.9, "id": "one", "attempt": 2}]
    many = {"plain": recording("plain", body), "empty": recording("empty", []), "steps": recording("steps", steps),
            "told": recording("told", body, _header(category="shop", notes="What it shows", cut_from={"recording": "plain", "start": 0.5, "end": 12.25})),
            "earlier-name": recording("earlier-name", body[:2], {k: v for k, v in _header().items() if k != "leafpeek"} | {"maplesyrup": "0.0.1"}),
            "bare": recording("bare", body[:2], {"type": "header", "format": 1}), "late": recording("late", body[:2], _header(format=99)),
            "broken": {"data/recordings/broken/recording.jsonl": {"text": json.dumps(_header()) + "\n{\"type\": \"fra"}},
            "no-lines": {"data/recordings/no-lines/recording.jsonl": {"text": ""}}, "no-header": {"data/recordings/no-header/recording.jsonl": {"text": '{"type": "note", "t": 1, "text": "x"}\n'}},
            "only-a-folder": {"data/recordings/only-a-folder": {"folder": True}}}
    many["labelled"] = {**recording("labelled", body), "data/recordings/labelled/labels.jsonl": {"text": "".join(json.dumps(one) + "\n" for one in (
        {"frame": "frames/000001.png", "values": {"level": 47}}, {"frame": "frames/000001.png", "values": {"level": 47}, "checked_by": "someone"}, {"frame": "frames/000002.png", "values": {}}))},
        "data/recordings/labelled/samples.jsonl": {"text": '{"file": "frames/000001.png"}\n\n{"file": "frames/000002.png"}\n'}}
    for name, files in many.items():
        yield {"case": f"recording info, {name}", "command": ["recording", "info", name], "files": files}
    yield {"case": "recording info of one that is not there", "command": ["recording", "info", "nowhere"]}
    everything = {file: what for files in many.values() for file, what in files.items()}
    yield {"case": "recording list", "command": ["recording", "list"], "files": {**everything, **recording(".unfinished", body)}}
    yield {"case": "recording list of none", "command": ["recording", "list"], "files": {"data/recordings": {"folder": True}}}
    for name in ("plain", "empty"):
        yield {"case": f"recording moments, {name}", "command": ["recording", "moments", name], "files": many[name]}
    yield {"case": "recording moments, a reason that is not known", "command": ["recording", "moments", "later"], "files": recording("later", [(0.5, LEVELS[0]), (1.0, "a reason of a later version")])}
    cut = ["recording", "cut", "plain", "part", "--category", "shop"]
    for name, more in (("a part", ["--start", "0.75", "--end", "2.25"]), ("from the beginning", ["--end", "1"]), ("the whole, with notes", ["--end", "100", "--notes", "All, é"]),
                       ("nothing in it", ["--start", "50", "--end", "60"]), ("its end before its start", ["--start", "2", "--end", "1"]), ("exactly at two pictures", ["--start", "1", "--end", "2"]), ("without an end", [])):
        yield {"case": f"recording cut, {name}", "command": [*cut, *more], "files": many["plain"]}
    yield {"case": "recording cut to a name that is taken", "command": [*cut, "--end", "1"], "files": {**many["plain"], **recording("part", [])}}
    yield {"case": "recording cut of one that is not there", "command": [*cut, "--end", "1"]}
    yield {"case": "recording cut of a part", "command": ["recording", "cut", "told", "part", "--category", "x", "--end", "2"], "files": many["told"]}
    yield {"case": "recording cut without a category", "command": cut[:4] + ["--end", "1"], "files": many["plain"]}
    for name, more in (("a category", ["--category", "shop"]), ("a category and notes", ["--category", "shop", "--notes", "é"]), ("empty notes", ["--category", "shop", "--notes", ""]), ("nothing", [])):
        for which in ("plain", "told"):
            yield {"case": f"recording describe, {name}, {which}", "command": ["recording", "describe", which, *more], "files": many[which]}
    yield {"case": "recording describe of one that is not there", "command": ["recording", "describe", "nowhere", "--category", "shop"]}
    yield {"case": "recording without what to do", "command": ["recording"]}


def _refusals() -> Iterator[Case]:
    for command in ("run", "overlay", "browser-share", "browser-app"):
        for port in ("70000", "-1", "many"):
            yield {"case": f"{command} at port {port}", "command": [command, *(["--page", "https://example.org"] if command == "overlay" else []), "--port", port]}
    for command in ("browser-share", "browser-app"):
        for given in (["here"], ["203.0.113.7"], ["192.168.1.300"], ["192.168.1.20", "8.8.8.8"], ["0.0.0.0"], ["fe80::1"], ["192.168.1.0/24"], [""]):
            yield {"case": f"{command} for the network {' '.join(given)!r}", "command": [command, "--network", *given]}
    yield {"case": "browser-share for the network, nobody named", "command": ["browser-share", "--network"]}
    yield {"case": "browser-app for the network, nobody named", "command": ["browser-app", "--network"]}
    yield {"case": "browser-app with a share that is no address", "command": ["browser-app", "--network", "--share", "nowhere:x"]}
    yield {"case": "overlay --join without a page", "command": ["overlay", "--join"]}
    for page in ("", "example.org", "http://example.org", "ftp://example.org", "https://", "https://example.org/page?x=1", "https://user:word@example.org", "https://exa mple.org", "https://example.org:99999"):
        yield {"case": f"overlay for the page {page!r}", "command": ["overlay", "--page", page, "--port", "70000"]}


def _rules() -> Iterator[Case]:
    yield {"case": "check-rules, nothing forbidden", "command": ["check-rules", "{folder}/work"], "files": {"work/a.py": {"text": "print('a')\n"}, "work/b.txt": {"text": "x"}}}
    yield {"case": "check-rules, an empty folder", "command": ["check-rules", "{folder}/work"]}
    yield {"case": "check-rules, forbidden things", "command": ["check-rules", "{folder}/work"], "files": {
        "work/a.py": {"text": "x = 1\nimport " + "pyn" + "put\nname = 'Read" + "ProcessMemory'\n"}, "work/below/b.rs": {"text": "fn a() {}\n// a note\nfn b() { Read" + "ProcessMemory(); }\n"}}}
    yield {"case": "check-rules of a folder that is not there", "command": ["check-rules", "{folder}/work/nowhere"]}
    yield {"case": "check-rules without a folder", "command": ["check-rules"]}


def cases() -> Iterator[Case]:
    for some in (_top, _items, _price, _following, _record, _doctor, _recording, _refusals, _rules):
        yield from some()
