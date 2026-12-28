"""Writes Python's answers for what a plugin draws: the host's check of it, the displays' reader and formats (leafpeek/host/ui_parts.py), and the kit
that a plugin builds on (leafpeek/plugin.py, leafpeek/ui_parts.py). Rust has to give the same (`leafpeek-dev ground rust/books/ground.jsonl`).

    python tools/answers_ground.py write            the book: rust/books/ground.jsonl
    python tools/answers_ground.py check            whether Python still gives the answers of the book; writes nothing
    python tools/answers_ground.py random N FILE    N more cases from a random generator, into a file that is not kept"""

from __future__ import annotations

import argparse
import copy
import dataclasses
import io
import contextlib
import json
import random
import sys
import tempfile
import threading
from collections.abc import Iterator
from contextlib import redirect_stderr
from datetime import timedelta, timezone
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

import answers_ground_cases as made  # noqa: E402
import leafpeek  # noqa: E402
from leafpeek import overlay  # noqa: E402
from leafpeek import plugin as kit  # noqa: E402
from leafpeek.builtin import change_channel, descriptions, gain_messages, inventory, minimap, player_shop, shop  # noqa: E402
from leafpeek.engine import analysis, state  # noqa: E402
from leafpeek.host import plugins as host_plugins  # noqa: E402
from leafpeek.host import ui_parts  # noqa: E402
from leafpeek.tables import icons, maps  # noqa: E402

BOOK = ROOT / "rust" / "books" / "ground.jsonl"
FORMAT = 1
Case = tuple[str, str, dict[str, Any]]  # the function, the case's name, and its arguments


def line(what: Any) -> str:
    """ASCII alone, since a case can hold half a letter."""
    return json.dumps(what, separators=(",", ":")) + "\n"


# ------------------------------------------------------------------------------------------------------------------------------------- the host's check


def an_icon(item: Any) -> int | None:
    """In place of LeafPeek's table: a number shows itself, but for one above 5,000,000; one name is known."""
    return {"Red Potion": 2000000}.get(item) if isinstance(item, str) else item if item <= 5_000_000 else None


def counted(ask: Any) -> dict[str, Any]:
    """What the check gives and has counted, or its refusal. What it had counted by then is no part of the answer: the host drops it."""
    count = ui_parts.Count()
    try:
        found = ask(count)
    except ui_parts.Wrong as why:
        return {"wrong": str(why)}
    return {"found": found, "count": dataclasses.asdict(count)}


def check_panel(panel: Any, called: str = "panel", groups: list[str] | None = None) -> dict[str, Any]:
    def ask(count: ui_parts.Count) -> dict[str, Any]:
        with mock.patch.object(icons, "find", an_icon):
            found = ui_parts.check_panel(panel, count, called, groups)
        return {"panel": found, "items": sorted(ui_parts.items_in(found))}

    return counted(ask)


def with_texts(entry: Any) -> Any:
    return ui_parts.with_texts(entry, lambda text: f"<{text}>")


def check_shape(shape: Any, groups: list[str] | None = None) -> dict[str, Any]:
    place = ("shape 1",)
    return counted(lambda count: ui_parts.check_grouped(shape, place, count, groups, lambda one: ui_parts.check_shape(one, place, count)))


def check_explains(given: Any, parts: int) -> dict[str, Any]:
    def ask(count: ui_parts.Count) -> list[Any]:
        found = ui_parts.check_explains(given, parts, count)
        return [[at, sorted(([*one[:3], *([list(map(list, one[3]))] if len(one) > 3 else [])] for one in told), key=json.dumps)] for at, told in sorted(found.items())]

    return counted(ask)


# --------------------------------------------------------------------------------------------------------------------------- the displays' reader, formats


def drawable(what: Any) -> Any:
    """With "�" for each half letter. Python hands one on to the display, which cannot draw it; a text in Rust cannot hold one."""
    if isinstance(what, str):
        return "".join("\ufffd" if "\ud800" <= letter <= "\udfff" else letter for letter in what)
    return {key: drawable(one) for key, one in what.items()} if isinstance(what, dict) else [drawable(one) for one in what] if isinstance(what, list) else what


def read(plugin: Any, chosen: dict[str, bool]) -> Any:
    return {"read": drawable(ui_parts.read(plugin, chosen)), "groups": [[name, group["description"], group["shown"]] for name, group in ui_parts.groups_of(plugin).items()]}


def numbers(number: float) -> list[str]:
    return [*(ui_parts.number_text(number, decimals) for decimals in range(4)), ui_parts.exact_price(number), ui_parts.short_price(number),
            ui_parts.price_text(number, True), ui_parts.price_range_text(number, number, True), ui_parts.price_range_text(number, number)]


def times(time: float, ahead: int) -> list[str]:
    """`ahead`: how many seconds the zone's clocks are ahead of UTC, and not 0, since Python takes that for UTC itself."""
    return [ui_parts.age_text(time), ui_parts.clock_text(time, "UTC"), ui_parts.clock_text(time, "no such zone"),
            ui_parts.clock_text(time, timezone(timedelta(seconds=ahead)))]


# --------------------------------------------------------------------------------------------------------------------------------------------- the kit


def build(recipe: Any, do: Any) -> Any:
    """A part, or what is in one, from `{"make": <its class>, <field>: …}`. An action is a name; `do` gives the function for it, always the same one."""
    if isinstance(recipe, list):
        return [build(one, do) for one in recipe]
    if not isinstance(recipe, dict) or "make" not in recipe:
        return recipe
    fields = {name: do(value) if name in ("action", "page") and value is not None else build(value, do) for name, value in recipe.items() if name != "make"}
    kind = recipe["make"]
    if kind == "Error":
        raise {"ValueError": ValueError, "LookupError": LookupError}[fields["kind"]](fields["text"])
    if kind == "Row":
        return kit.Row(*fields.pop("parts"), **fields)
    if kind == "When":
        return kit.When(fields["items"], **fields["groups"])
    if kind == "Explains":
        return kit.Explains(fields["item"], [tuple(one) if isinstance(one, list) else kit.Unread.of(one) for one in fields["of"]])
    if kind in ("Box", "Text"):
        return getattr(overlay, kind)(**fields)
    if kind in ("Series", "Band"):
        fields["points"] = [tuple(point) for point in fields["points"]]
    if kind == "Pairs":
        fields["pairs"] = [tuple(pair) for pair in fields["pairs"]]
    if kind == "Cell" and "price_range" in fields:
        fields["price_range"] = tuple(fields["price_range"])
    return getattr(kit, kind)(**fields)


def real(number: float | None) -> float | None:
    """With a fraction, since Rust keeps a time and a place so whatever the message had."""
    return None if number is None else float(number)


def plugin(messages: list[Any], draw: Any, web_panel: Any = None, overview: Any = None, data: Any = None) -> dict[str, Any]:
    """What a plugin sends for these messages and what it is told, when it draws these recipes."""
    told: list[Any] = []
    functions: dict[str, Any] = {}

    def do(name: str) -> Any:
        return functions.setdefault(name, lambda *given: told.append(["act", name, *given]))

    one = kit.Plugin()
    one._out = io.StringIO()

    def drawn(state: kit.State) -> Any:
        told.append(["draw", real(state.time), {name: [value.value, real(value.read_at), value.visible, real(state.looked_at(name))] for name, value in state.values.items()},
                     {name: [*map(real, (area.x, area.y, area.width, area.height)), area.reason, area.scale] for name, area in state.areas.items()},
                     state.scale, real(state.text_size), real(state.picture_time), real(state.new_picture_time),
                     [[part.reader, part.part, part.code, dict(part.facts), part.place and [*map(real, part.place)]] for part in state.unread]])
        return build(draw, do)

    one.draw(drawn)
    if web_panel is not None:
        one.web_panel(lambda state: build(web_panel, do))
    if overview is not None:
        one.overview(lambda state: build(overview, do))
    one.data(lambda: build(data, do))
    one.on_start(lambda: told.append(["start", str(one.data_folder), dict(one.settings), one.leafpeek_version]))
    one.on_settings(lambda settings: told.append(["settings", dict(settings)]))
    one.on_click(lambda key: told.append(["clicked", key]))
    one.on_handed(lambda handed: told.append(["handed", handed]))
    one.on_end(lambda: told.append(["end"]))
    for kind in {message["event"]["kind"] for message in messages if message["type"] == "event"}:
        one.on(kind)(lambda event: told.append(["event", event.kind, event.stint, real(event.time), event.sequence, event.data]))
    with redirect_stderr(io.StringIO()):
        for message in copy.deepcopy(messages):
            if message["type"] == "goodbye":
                one.finish()
            else:
                one.receive(message)
    return {"sent": one._out.getvalue().splitlines(), "told": told}


def same_name(name: str | None, folded: str | None) -> bool | None:
    return kit.same_name(name, folded)


def set_aside(files: dict[str, str], path: str, companions: list[str]) -> dict[str, Any]:
    """In a folder with these files, by their names. A name that ends in "/" is a folder."""
    with tempfile.TemporaryDirectory() as folder:
        for name, content in files.items():
            (Path(folder) / name).mkdir() if name.endswith("/") else (Path(folder) / name).write_text(content, encoding="utf-8")
        try:
            found: dict[str, Any] = {"at": kit.set_aside(Path(folder) / path, companions).name}
        except OSError as why:
            found = {"error": type(why).__name__}
        return found | {"files": {one.name: one.read_text(encoding="utf-8") if one.is_file() else None for one in sorted(Path(folder).iterdir())}}


VALUES = (inventory, player_shop, shop, descriptions, gain_messages, minimap, maps, change_channel)  # where the readers' values are


def value(kind: str, given: Any) -> Any:
    """A reader's value as a plugin gets it (`leafpeek.host.plugins.plain`). It is made anew from `{"make": <its class>, <field>: …}`; Rust makes its own from Python's JSON, and must write
    the same again: every field by its name, and in its place."""
    def of(recipe: Any) -> Any:
        if isinstance(recipe, list):
            return tuple(map(of, recipe))
        if not isinstance(recipe, dict):
            return recipe
        fields = {name: of(one) for name, one in recipe.items() if name != "make"}
        return next(getattr(where, recipe["make"]) for where in VALUES if hasattr(where, recipe["make"]))(**fields)

    return host_plugins.plain(of(given))


def message(kind: str, **given: Any) -> str:
    """A message as LeafPeek's own code sends it to a plugin, whose program is only pretended here. As text, so that how it is written is compared too."""
    sent: list[Any] = []
    process = SimpleNamespace(send=sent.append, send_state=lambda state: None, stepped=lambda now: None, waiting=0, stuck=False, running=True)
    running = SimpleNamespace(_process=process, _pass=sent.append, _hide=None, closed=False, on=True, problem="", own_settings=lambda: given["settings"])
    if kind == "hello":
        class Pretended(host_plugins._Process):
            def _prepare(self, *_: Any) -> None:
                pass

            def send(self, message: Any) -> None:
                sent.append(message)
                raise InterruptedError  # so that nothing is started for it

            def end(self, *_: Any) -> None:
                pass

        manifest = SimpleNamespace(command=[], folder=None, name="x")
        with mock.patch.object(host_plugins.platform, "processes", lambda: SimpleNamespace(start=lambda *_, **__: None)), \
                mock.patch.object(host_plugins.leafpeek, "__version__", given["leafpeek"]), contextlib.suppress(InterruptedError):
            Pretended(manifest, PurePosixPath(given["data_folder"]), given["settings"], tasks_folder=given["tasks_folder"], pictures_from=given["pictures_from"])
    elif kind == "event":
        running._events = SimpleNamespace(poll=lambda: [state.Event(**given["event"])])
        host_plugins.Running.step(running, 0.0, b"")
    elif kind == "state":
        given["areas"] = host_plugins.areas_for_plugins({name: analysis.ReadArea(*area) for name, area in given["areas"].items()})
        given["unread"] = host_plugins.unread_for_plugins(analysis.UnreadPart(**one | {"facts": tuple(map(tuple, one["facts"]))}) for one in given["unread"])
        given["values"] = {name: state.Accepted(*one) for name, one in given["values"].items()}
        plugin = SimpleNamespace(step=lambda now, message: sent.append(json.loads(message)))
        host_plugins.Plugins.step(SimpleNamespace(_closed=False, all=[plugin]), 0.0, given)
    elif kind == "goodbye":
        host_plugins._Process.ask_to_end(SimpleNamespace(send=sent.append, _changed=threading.Condition()))
    elif kind == "settings":
        host_plugins.Running.configure(running)
    else:
        getattr(host_plugins.Running, {"handed": "hand"}.get(kind, kind))(running, *given.values())
    return json.dumps(sent[0])


json_text = json.dumps  # where an argument is called `json`
ASKED = {one.__name__: one for one in (check_panel, with_texts, check_shape, check_explains, read, numbers, times, plugin, same_name, set_aside, message)} | {"value": lambda kind, json: json_text(json)}  # its cases have Python's JSON already (`with_values`)


def with_values(given: Iterator[Case]) -> Iterator[Case]:
    for function, name, arguments in given:
        yield function, name, {"kind": arguments["kind"], "json": value(**arguments)} if function == "value" else arguments


def lines(given: Iterator[Case]) -> Iterator[str]:
    """The same question is asked once, under its first name."""
    asked = set()
    yield line({"book": "ground", "format": FORMAT, "leafpeek": leafpeek.__version__})
    for function, name, arguments in with_values(given):
        question = function, json.dumps(arguments)
        if question in asked:
            continue
        asked.add(question)
        yield line({"function": function, "case": name, "arguments": arguments, "answer": ASKED[function](**copy.deepcopy(arguments))})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("write", "check", "random"))
    parser.add_argument("count", nargs="?", type=int)
    parser.add_argument("file", nargs="?", type=Path)
    given = parser.parse_args()
    if given.what == "random":
        if given.count is None or given.file is None:
            parser.error("random needs a number and a file")
        given.file.write_text("".join(lines(made.random_cases(given.count, random.Random(1)))), encoding="ascii")
        return 0
    book = "".join(lines(made.cases()))
    if given.what == "write":
        BOOK.write_text(book, encoding="ascii", newline="\n")
        print(f"{book.count(chr(10)) - 1} cases, {len(book) / 1e6:.2f} MB")
        return 0
    different = [number for number, (one, other) in enumerate(zip(book.splitlines()[1:], BOOK.read_text(encoding="ascii").splitlines()[1:], strict=True), 1) if one != other]
    print(f"{len(different)} cases differ{': ' + ', '.join(map(str, different[:10])) if different else ''}")
    return 1 if different else 0


if __name__ == "__main__":
    raise SystemExit(main())
