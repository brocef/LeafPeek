"""Writes what the Debugger and Party Quester answer the host, step by step. The Rust plugins then have to answer the same.

    python tools/answers_small_plugins.py write   runs the plugins' tests and the made evenings, and writes rust/books/debugger.jsonl and quester.jsonl
    python tools/answers_small_plugins.py say <plugin> <run> <step>   prints the message and Python's whole answer at a step of a run, from 1
    python tools/answers_small_plugins.py check   says whether Python still answers the books' messages so, and writes nothing

A book is a list of runs. Each run is a plugin that has just started, and each line one message of the host to it, with the drawing that it sends back:

    {"run": "test_a_window_that_was_lost_ends_nothing", "given": {"type": "state", ...}, "answer": {"type": "draw", ...}}

- `"web": true` in a run's first line: the plugin runs inside a web page.
- To keep the books small, a state is written as what changed since the last state in the book, and an answer as what changed since the last answer, also those of the run before. `{"~": {key: change}, "-": [key]}`
  changes these keys of an object or places of a list, and takes these keys away; anything else takes the old one's place. A message that is not a state is whole.
- A long answer, and each of the evenings that the generator makes, is written as `{"sha256": the first 16 digits}` of its text: the keys in their order, no spaces, only ASCII. The next change
  is from the last answer that is written out. `say <run> <step>` prints what Python answers there.
- A number with at most 15 digits stands as it is, since every bit of it comes back from them; any other as `{"f64": ...}`, as in the other books. A checksum is of a text in which each number
  with a fraction stands in that second form.
- In an answer, a number without a fraction is written as a whole number, since JSON makes no difference between 5 and 5.0; Python's plugins send now one and now the other. Its `data` alone
  stays exactly as it was sent, also in the order of its keys, and goes into a checksum as its text (`json.dumps`): Party Quester's is passed on to other players.
- Without an answer (null) the plugin sent nothing.

The messages come from the tests, which are run here while every state and event that they give the plugins is written down, and from evenings that a simple generator of our own
makes up (`answers_small_plugins_made.py`). All names in them are made up. **Tests that read the owner's recordings are never run here** (`owner_data`), since those show real players' names, and
`write` stops at a character or seller whose name is not in `NAMES`. A message to which Python's plugin fails is left out and counted, since the words of an error are Python's."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib
import io
import json
import sys
import time
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

import pytest  # noqa: E402

import answers  # noqa: E402
import answers_small_plugins_made as made  # noqa: E402
from leafpeek.plugin import Event, State  # noqa: E402
from leafpeek.plugins.debugger import main as debugger  # noqa: E402
from leafpeek.plugins.party_quester import main as quester  # noqa: E402

BOOKS = {"debugger": debugger, "quester": quester}
TESTS = {"debugger": ("test_debugger.py", "test_debugger_unread.py", "test_remembered_on_real_pictures.py"), "quester": ("test_party_quester.py", "test_party_quester_party.py")}
NOT_RUN = "not host and not browser and not width and not whole_way and not on_the_overlay and not in_sight_before and not cut_on"  # they start a host, measure letters, or read whole pictures
MOST_OF_A_TEST = 8  # runs of the Debugger from one test; one that tries every place of a box has hundreds
NAMES = {"", "Ann", "Ben", "Lara", "Me", "Other", "SeIIer", "Seller", "Somebody", "Someone Else"}  # the made-up characters and sellers of the tests and of the made evenings
LARGEST = 30_000  # letters of a message from a test; the made evenings have a smaller one for the same limit
WHOLE = 5_000  # letters of an answer that is written out
Message = dict[str, Any]
Run = tuple[str, bool, list[Message]]  # its name, whether it is inside a web page, and what the host sends


# --- the messages of the tests -----------------------------------------------------------------------------------------------------


def state_message(state: State) -> Message:
    """A state as the host sends it."""
    return json.loads(json.dumps({
        "type": "state", "time": state.time, "scale": state.scale, "text_size": state.text_size, "picture_time": state.picture_time, "new_picture_time": state.new_picture_time,
        "values": {name: {"value": one.value, "read_at": one.read_at, "visible": one.visible} for name, one in state.values.items()},
        "areas": {name: {"x": one.x, "y": one.y, "width": one.width, "height": one.height, "reason": one.reason, "scale": one.scale} for name, one in state.areas.items()},
        "unread": [{"reader": one.reader, "part": one.part, "code": one.code, "facts": dict(one.facts), "place": one.place} for one in state.unread]}))


def event_message(event: Event) -> Message:
    return {"type": "event", "event": {"kind": event.kind, "stint": event.stint, "time": event.time, "sequence": event.sequence, "data": dict(event.data)}}


class Listener:
    """Writes down what the tests give the plugins. As a plugin of pytest it knows the test's name."""

    def __init__(self) -> None:
        self.test = ""
        self.runs: dict[str, dict[Any, list[Message]]] = {}
        self.kept: list[Any] = []  # what the runs are told apart by must live as long as they do
        self.remembered: set[int] = set()  # the states that were shown with a memory, whose other showings are no run of their own

    def pytest_runtest_setup(self, item: pytest.Item) -> None:
        self.test = item.nodeid.split("::")[-1].encode("ascii", "backslashreplace").decode("ascii")[:120]

    def add(self, owner: Any, message: Message, state: State | None = None) -> None:
        self.kept += (owner, state)
        if state is not None and owner is not state:
            self.remembered.add(id(state))
        its = self.runs.setdefault(self.test, {}).setdefault(id(owner), [])
        if message["type"] != "state" or not its or its[-1] != message:
            its.append(message)

    def taken(self, most: int | None = None) -> Iterator[Run]:
        """`most`: how many runs of one test function, with all that it is given; they are spread over all of them."""
        functions: dict[str, list[Run]] = {}
        for test, runs in self.runs.items():
            chosen = [its for owner, its in runs.items() if owner not in self.remembered and any(one["type"] == "state" for one in its) and max(len(json.dumps(one)) for one in its) <= LARGEST]
            functions.setdefault(test.partition("[")[0], []).extend((f"{test}{f' {n}' if len(chosen) > 1 else ''}", False, its) for n, its in enumerate(chosen, 1))
        for its in functions.values():
            yield from its if most is None or len(its) <= most else (its[n * len(its) // most] for n in range(most))


@contextlib.contextmanager
def listening_to_quester(listener: Listener) -> Iterator[None]:
    """Each `PartyQuester` that a test makes is a run."""
    kind, patched = quester.PartyQuester, pytest.MonkeyPatch()

    def listen(name: str, message: Any) -> None:
        real = getattr(kind, name)

        def told(self: Any, *given: Any) -> Any:
            listener.add(self, message(*given))
            return real(self, *given)

        patched.setattr(kind, name, told)

    listen("see", state_message)
    listen("ended", event_message)
    listen("typed", lambda item, text: {"type": "input", "id": f"typed {item}", "text": text})
    listen("handed", lambda data: {"type": "handed", "data": data})
    yield
    patched.undo()


@contextlib.contextmanager
def listening_to_debugger(listener: Listener) -> Iterator[None]:
    """Each memory that a test makes is a run, and each state that it shows without one."""
    patched = pytest.MonkeyPatch()

    def listen(name: str) -> None:
        real = getattr(debugger, name)

        def told(state: State, *given: Any, **named: Any) -> Any:
            memory = next((one for one in (*given, *named.values()) if isinstance(one, debugger.Remembered)), None)
            with contextlib.suppress(ValueError):  # a number of thousands of digits, which no message can hold
                listener.add(memory or state, state_message(state), state)
            return real(state, *given, **named)

        patched.setattr(debugger, name, told)

    for name in ("boxes", "placed", "items", "numbers", "unread", "unread_rows"):
        listen(name)
    yield
    patched.undo()


def from_tests(which: str) -> list[Run]:
    listener = Listener()
    listening = listening_to_quester if which == "quester" else listening_to_debugger
    with listening(listener), contextlib.redirect_stdout(io.StringIO()) as said:
        code = pytest.main(["-q", "-n", "0", "-p", "no:cacheprovider", "-m", "not owner_data", "-k", NOT_RUN, *(str(ROOT / "tests" / name) for name in TESTS[which])], plugins=[listener])
    if code != 0:
        raise SystemExit(f"the tests of {which} do not pass, so nothing is written:\n{said.getvalue()[-3000:]}")
    print(said.getvalue().strip().splitlines()[-1])
    return list(listener.taken(MOST_OF_A_TEST if which == "debugger" else None))


# --- what Python answers -----------------------------------------------------------------------------------------------------------


class Player:
    """A plugin that has just started, given one message after the other."""

    def __init__(self, which: str, web: bool) -> None:
        self.module = importlib.reload(BOOKS[which])  # each plugin is one object of its module
        if web:
            self.module.in_a_web_page = lambda: True
        self.plugin = self.module.plugin
        self.plugin.receive({"type": "hello", "data_folder": "."})

    def answer(self, message: Message) -> Message | None:
        """The drawing it sends back, or None. ValueError when the plugin fails."""
        self.plugin._out = io.StringIO()
        with contextlib.redirect_stderr(io.StringIO()) as wrong:
            self.plugin.receive(message)
        if wrong.getvalue():
            raise ValueError(wrong.getvalue().strip().splitlines()[-1])
        sent = self.plugin._out.getvalue()
        return json.loads(sent) if sent else None


def names_in(message: Message) -> set[str]:
    """The characters and sellers that a state names. The members of a party come only from tests and made messages, never from a picture."""
    values = message.get("values", {})
    found = [values[name]["value"] for name in ("character_name", "character_name_folded") if name in values]
    shop = values.get("player_shop", {}).get("value") or {}
    return {one for one in (*found, shop.get("seller")) if one}


def possible(message: Message) -> bool:
    """Whether a host can send it: a fact of a part is a whole number that fits in 64 bits, or a text (docs/plugins.md, "Parts that do not read"). Tests try others too."""
    return all(isinstance(fact, str) or type(fact) is int and abs(fact) < 2 ** 63 for one in message.get("unread", ()) for fact in one["facts"].values())


def seen(line: str) -> str:
    """The line with each letter that nobody sees, or that ends a line for some programs, as its number."""
    return "".join(letter if letter.isprintable() or letter == "\n" else json.dumps(letter)[1:-1] for letter in line)


# --- a book's form -----------------------------------------------------------------------------------------------------------------


def simple(what: Any) -> Any:
    """A message with each number without a fraction as a whole one."""
    if isinstance(what, dict):
        return {key: simple(one) for key, one in what.items()}
    if isinstance(what, list):
        return [simple(one) for one in what]
    return int(what) if isinstance(what, float) and what.is_integer() else what


def drawn_of(answer: Message | None) -> Any:
    """An answer as the book has it: only its `data` stays as it is, with 5.0 told from 5, since pages pass that on to other players."""
    return answer and {key: one if key == "data" else simple(one) for key, one in answer.items()}


def short(what: Any) -> Any:
    """What `answers.written` gave, with the numbers of at most 15 digits as they are."""
    if isinstance(what, list):
        return [short(one) for one in what]
    if not isinstance(what, dict):
        return what
    if what.keys() == {"f64"}:
        number = answers.read_back(what)
        return number if float(f"{number:.15g}") == number and 1e-5 < abs(number) < 1e15 else what
    return {key: short(one) for key, one in what.items()}


def long(what: Any) -> Any:
    """And back."""
    if isinstance(what, float):
        return answers.written(what)
    if isinstance(what, list):
        return [long(one) for one in what]
    return {key: long(one) for key, one in what.items()} if isinstance(what, dict) else what


def checksum(answer: Any) -> str:
    """The data goes into it as the text that is sent, with its keys in their own order."""
    answer = {**answer, "data": json.dumps(answers.read_back(answer["data"]))}
    return hashlib.sha256(json.dumps(answer, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]


def same(one: Any, other: Any) -> bool:
    """Equal with their keys in the same order, which `==` does not ask: the Debugger tells the facts of a part in the order in which they come."""
    return one == other and json.dumps(one) == json.dumps(other)


def change(old: Any, new: Any) -> Any:
    """What makes `new` of `old`, both as `answers.written` gives them; the new one itself where that is no longer, or where the change would leave the keys in another order: the
    Debugger draws the areas in the order in which the host sends them."""
    if isinstance(old, dict) and isinstance(new, dict) and "f64" not in old and "f64" not in new:
        keys: Iterable[Any] = [key for key in new if key not in old or not same(old[key], new[key])]
        gone = [key for key in old if key not in new]
    elif isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        keys, gone = [n for n in range(len(new)) if not same(old[n], new[n])], []
    else:
        return new
    has = (lambda key: key in old) if isinstance(old, dict) else (lambda key: True)
    found = {"~": {str(key): change(old[key], new[key]) if has(key) else new[key] for key in keys}} | ({"-": gone} if gone else {})
    if isinstance(new, dict) and [*(key for key in old if key in new), *(key for key in new if key not in old)] != list(new):
        return new
    return min(found, new, key=lambda one: len(json.dumps(one)))


def changed(old: Any, what: Any) -> Any:
    """The new one again."""
    if not isinstance(what, dict) or "~" not in what:
        return what
    if isinstance(old, list):
        return [changed(one, what["~"][str(n)]) if str(n) in what["~"] else one for n, one in enumerate(old)]
    kept = {key: one for key, one in old.items() if key not in what.get("-", ())}
    return kept | {key: changed(old.get(key), one) for key, one in what["~"].items()}


def lines_of(which: str, runs: Iterable[Run], count: dict[str, int]) -> Iterator[str]:
    """The book's lines. A run without a drawing in it is left out."""
    state = last = None
    for name, web, messages in runs:
        player, first, drawn, lines, before = Player(which, web), True, False, [], (state, last)
        for message in messages:
            if not possible(message):
                count["impossible"] += 1
                continue
            try:
                answer = player.answer(message)
            except ValueError as error:
                count[f"Python fails: {error}"[:160]] = count.get(f"Python fails: {error}"[:160], 0) + 1
                break  # what the plugin kept can be half done
            given, answer = answers.written(message), answers.written(drawn_of(answer))
            told = given if message["type"] != "state" or state is None else change(state, given)
            assert message["type"] != "state" or same(changed(state, told), given)
            said = answer if answer is None or last is None else change(last, answer)
            assert answer is None or same(changed(last, said), answer)
            strange = names_in(message) - NAMES
            if strange:
                raise SystemExit(f"{name}: {len(strange)} names of characters that are not known to be made up, so nothing is written")
            state = given if message["type"] == "state" else state
            if answer is not None and (name.startswith(made.MANY) or len(json.dumps(said)) > WHOLE):
                said = {"sha256": checksum(answer)}
            elif answer is not None:
                last = answer
            drawn = drawn or answer is not None
            lines.append(seen(answers.line({"run": name, **({"web": True} if web and first else {}), "given": short(told), "answer": short(said)})))
            first = False
        if drawn:
            count["runs"] += 1
            count["steps"] += len(lines)
            yield from lines
        else:
            state, last = before


def write(which: str) -> None:
    count = {"runs": 0, "steps": 0, "impossible": 0}
    lines = [answers.line({"book": f"plugin {which}", "format": answers.FORMAT, "leafpeek": answers.leafpeek.__version__}),
             *lines_of(which, [*from_tests(which), *made.runs(which)], count)]
    size = answers.write(answers.BOOKS / f"{which}.jsonl", lines) and (answers.BOOKS / f"{which}.jsonl").stat().st_size
    print(f"{which}: {size / 1e6:.2f} MB, {count}")


def replayed(which: str) -> Iterator[tuple[str, Message, Any, Any]]:
    """Each step of a book: its run, the whole message, what the book has for its answer, and Python's answer now."""
    player = run = state = last = None
    for one in map(long, map(json.loads, answers.lines_of(f"{which}.jsonl"))):
        if one["run"] != run:
            player, run = Player(which, one.get("web", False)), one["run"]
        given, said = one["given"], one["answer"]
        if "~" in given or given.get("type") == "state":
            given = state = changed(state, given)
        if said is not None and "sha256" not in said:
            said = last = changed(last, said)
        yield run, given, said, answers.written(drawn_of(player.answer(answers.read_back(given))))


def check(which: str) -> bool:
    """Whether Python gives the book's answers to the book's messages."""
    steps, wrong = 0, dict[str, None]()
    for run, _, said, now in replayed(which):
        steps += 1
        if not same(said, {"sha256": checksum(now)} if said is not None and "sha256" in said else now):
            wrong[run] = None
    print(f"{which}: {steps} steps, {len(wrong)} runs differ", *[*wrong][:10], sep="\n  ")
    return not wrong


def say(which: str, run: str, step: int) -> None:
    given, now = [(given, now) for its, given, _, now in replayed(which) if its == run][step - 1]
    print(json.dumps({"given": answers.read_back(given), "answer": answers.read_back(now)}, indent=1, ensure_ascii=False))


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("what", choices=("write", "check", "say"))
    asked.add_argument("where", nargs="*", help="for say: the plugin, the run and the step")
    given, start = asked.parse_args(), time.monotonic()
    what = given.what
    if what == "say":
        which, run, step = given.where
        say(which, run, int(step))
        return 0
    fine = all([write(which) is None if what == "write" else check(which) for which in BOOKS])
    print(f"{time.monotonic() - start:.0f} s")
    return 0 if fine else 1


if __name__ == "__main__":
    raise SystemExit(main())
