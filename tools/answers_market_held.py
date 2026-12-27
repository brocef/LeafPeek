"""The Market Analyzer's book of hard evenings: another program holds its database now and then, and one seller's visits can never be stored.

    python tools/answers_market_held.py write      rust/books/market-held.jsonl.gz: Python's answers
    python tools/answers_market_held.py check      says whether Python still answers as that book says, and writes nothing

The evenings are those of the book of whole evenings (tools/answers_market.py, which tells the form) and some by chance, played on a real file. An evening's line
has `refuses` too: a seller whose visits a trigger of the database refuses, or null. A step has besides:

- `held`: what the other program's connection has begun during the step: `begin` (it reads, so a write is refused when it is to be kept), `begin immediate` (it is
  about to write, so a write is refused at its beginning), `begin exclusive` (nobody else can read either), or null.
- `log`: the lines that the plugin writes into its log. Of an error only the last one, with its kind and its text.

The last step of each evening is the host's `goodbye`, at which the plugin writes what still waits. The database is read through the other program's connection.
Nobody waits for a lock here: the wait is set to 0, which the plugin keeps, since it only ever makes it shorter."""

from __future__ import annotations

import argparse
import contextlib
import gzip
import importlib.util
import io
import json
import re
import sqlite3
import sys
import tempfile
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]

import answers_market as whole  # noqa: E402

BOOK = ROOT / "rust/books/market-held.jsonl.gz"
FORMAT = 1
HOLDS = ("begin", "begin immediate", "begin exclusive")
Evening = tuple[dict[str, Any], list[dict[str, Any]]]


def trigger(seller: str) -> str:
    return f"create trigger refuses before insert on visits when new.seller = '{seller}' begin select raise(abort, 'no visits of this seller'); end"


def held(number: int, evening: Mapping[str, Any], steps: Iterable[Mapping[str, Any]]) -> Evening:
    """The evening with another program that holds the database for some steps and lets go again, by chance."""
    chance, hold, left, found, last = whole.Chance(number), None, 2, [], 0.0
    for step in steps:
        if not left:
            hold = None if hold else chance.one(HOLDS)
            left = 1 + chance.below(14 if hold else 9)
        left -= 1
        last = step["at"]
        found.append({"at": last, "message": step["message"], "held": hold})
    found.append({"at": last + 0.5, "message": {"type": "goodbye"}, "held": hold if number % 2 else None})
    refuses = chance.one((None, "Seller A", "Seller B"))
    return {"evening": f"held {number}: {evening['evening']}", "database": evening["database"], "notice": evening["notice"], "refuses": refuses}, found


def evenings() -> Iterator[Evening]:
    of_tests = [one for one in whole.read() if any("player_shop" in step["message"].get("values", {}) for step in one[1]) and len(one[1]) > 3
                and str(2**70) not in json.dumps(one[1])]
    for number, one in enumerate(of_tests[::3]):
        yield held(number, *one)
    for number in range(1001, 1013):
        evening, steps = whole.by_chance(number)
        yield held(number, evening, steps[:160])


def said(text: str) -> list[str]:
    """A plugin's log without the ways that led to an error, and without the errors that led to it."""
    text = re.sub(r"Traceback \(most recent call last\):\n(?:(?: .*)?\n)*?(\w[^\n]*)\n(?=(\n[^\n]*\n\nTraceback)?)", lambda found: "" if found[2] else found[1].split(".", 1)[-1] + "\n"
                  if re.match(r"[\w.]+\.\w+: ", found[1]) else found[1] + "\n", text)
    return [line for line in text.splitlines() if line and not line.startswith("The above exception was the direct cause")]


def answered(evening: Mapping[str, Any], steps: Iterable[Mapping[str, Any]]) -> Iterator[dict[str, Any]]:
    """The steps with Python's answers, as `answers_market.answered` gives them."""
    from leafpeek.plugins.market_analyzer.store import Store

    spec = importlib.util.spec_from_file_location("_market_analyzer_of_an_evening", whole.MAIN)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    plugin, analyzer, out, now = module.plugin, module.analyzer, io.StringIO(), 0.0
    plugin._out = out
    analyzer.clock = lambda: now
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        path = Path(folder) / "scans.sqlite3"
        known: whole.Rows = {}
        if evening["database"] is not None:
            whole._made(path, evening["database"])
            known = {table: [list(row) for row in rows] for table, rows in evening["database"]["rows"].items()}
        store = Store(path)
        store._db.execute("pragma busy_timeout = 0")
        other = sqlite3.connect(path, isolation_level=None)
        if evening["refuses"]:
            other.execute(trigger(evening["refuses"]))
        analyzer.open(store, evening["notice"])
        drawn: dict[str, Any] = dict.fromkeys(whole.DRAWN)
        hold = None
        try:
            for step in steps:
                now = step["at"]
                if step["held"] != hold:
                    if hold:
                        other.execute("rollback")
                    if hold := step["held"]:
                        other.execute(hold)
                        other.execute("select count(*) from visits").fetchall()  # from here on it reads
                answer = {name: step[name] for name in ("at", "message", "held")}
                out.seek(0)
                out.truncate()
                log = io.StringIO()
                with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                    if step["message"]["type"] == "goodbye":
                        plugin.finish()
                    else:
                        plugin.receive(step["message"])
                if sent := out.getvalue():
                    message = json.loads(sent)
                    shown = {name: message.get(name) for name in whole.DRAWN}
                    answer["draw"] = {name: shown[name] for name in whole.DRAWN if shown[name] != drawn[name]}
                    drawn = shown
                answer["log"] = said(log.getvalue())
                after = whole.contents(other)
                answer["database"] = whole.changes(known, after)
                known = after
                yield answer
        finally:
            store.close()
            other.close()


def write(book: Path = BOOK) -> str:
    lines, many, steps_ = [{"book": "market-held", "format": FORMAT}], 0, 0
    for evening, steps in evenings():
        whole.refuse_real_names(evening, steps)
        answers = list(answered(evening, steps))
        lines += [evening, *answers]
        many, steps_ = many + 1, steps_ + len(answers)
    text = "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n" for line in lines)
    book.write_bytes(gzip.compress(text.encode(), 9, mtime=0))
    return f"{many} evenings, {steps_} steps, {book.stat().st_size / 1000:.0f} kB"


def read(book: Path = BOOK) -> list[Evening]:
    found: list[Evening] = []
    with gzip.open(book, "rt", encoding="utf-8") as lines:
        assert json.loads(next(lines)) == {"book": "market-held", "format": FORMAT}
        for text in lines:
            line = json.loads(text)
            if "evening" in line:
                found.append((line, []))
            else:
                found[-1][1].append(line)
    return found


def differences(them: Iterable[Evening]) -> Iterator[str]:
    for evening, steps in them:
        for number, (was, now) in enumerate(zip(steps, answered(evening, steps)), 1):
            if was != json.loads(json.dumps(now)):
                yield f"{evening['evening']}, step {number}: {', '.join(name for name in now if now[name] != was.get(name))}"
                break


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("write", "check"))
    if parser.parse_args().do == "write":
        print(write())
        return 0
    book = read()
    found = list(differences(book))
    print(*found, f"{len(book)} evenings, {len(found)} differ", sep="\n")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
