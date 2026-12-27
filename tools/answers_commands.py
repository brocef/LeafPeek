"""The answer book of the commands for players and for authors of plugins: what `leafpeek ...` prints, which files it writes and how it ends.

    python tools/answers_commands.py check     does Python still answer as the book says?
    python tools/answers_commands.py write     the book anew, from the cases in tools/answers_commands_made.py

The book is `rust/books/commands.jsonl.gz`: JSON, a line for each case, packed with gzip. The first line is {"book": "commands", "format": 1}. Every other line has

- `case`, a name, and `command`, the words after `leafpeek`;
- `files`: what is in the folder of the case before, by path. The LeafPeek folder (LEAFPEEK_DATA) is `data`, and `work` is beside it. A file is {"text": ...} ({folder} in it stands for the folder of the case), {"hex": ...} or
  {"picture": a file of this repository}; {"folder": true} is an empty folder, and {"database": {"schema": [SQL], "rows": {table: rows}}} an SQLite file (as in market.jsonl.gz);
- `now`: the time of day, in seconds since 1970, where the command asks for it;
- `game`, for `read`, `events`, `record` and `doctor`: a made game in place of the real one. `permitted`: whether pictures may be taken. `script`: what each try for a picture
  meets, in order: "frame" (a picture at the window's size), [width, height] (the window changes to this size, and a picture at it), a {"picture": ...} of this repository (the window gets its size),
  "minimized", "stop" (Ctrl+C is pressed), "gone" (the window has closed: it is not found once). After the script come more frames. The window's size is 32 x 24 at first, its number 7, its owner
  "wine", its title "MapleStory", and its place (100, 50). The clock for all of this begins at 1000 seconds and moves only when the command waits: a picture takes no time;
- `typed`: lines on standard input, all there at the start.

`answer`:
- `exit`: the exit code;
- `out` and `err`: what is printed, line by line. Where `words` is false, the words are those of Python's own reader of arguments (help, and what it refuses): then they are not in
  the book, and only on which of the two something stood is to be equal;
- `fails`: Python ends here with an error it does not catch, of this kind, and prints its traceback (not in the book). LeafPeek in Rust is to say in one line what is wrong instead;
- `files`: the files and folders that are new or others than before, or null for one that is gone. A picture is {"size": [width, height]}, with {"same as": the given picture} where its
  pixels are that one's.

Words that stand for something else: {version} LeafPeek's version; {folder} the folder of the case, with / between the names after it; {time}, {system} and {details} in a recording's
first line, where the time, the operating system and what it says of itself stand.

`run`, `overlay`, `browser-share` and `browser-app` are here only as far as they open no port and no window: their arguments and refusals. Everything is made up, and the names of players are refused when they are not in
`answers_market.MADE_UP` or among those that tools/answer_pictures.py draws."""

from __future__ import annotations

import argparse
import contextlib
import gzip
import io
import json
import logging
import os
import shutil
import sys
import tempfile
import types
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

import answers_market  # noqa: E402
import leafpeek  # noqa: E402
from leafpeek import cli, platform  # noqa: E402
from leafpeek.frames import data, pictures, recording  # noqa: E402
from leafpeek.platform.base import CaptureReason, CaptureResult, Frame, FrameSource, GameWindow, Permissions, Rect, Size, WindowFinder  # noqa: E402
from leafpeek.host import page_link, web_page  # noqa: E402
from leafpeek.tools import browser_share, doctor, following, price, record  # noqa: E402

BOOK = ROOT / "rust/books/commands.jsonl.gz"
FORMAT = 1
Case = dict[str, Any]
CLOCK = 1000.0


class Started(BaseException):
    """A case would have started LeafPeek, or opened a port: no case may, so this is no `Exception`, and stops the book."""


def _started(*_: Any, **__: Any) -> Any:
    raise Started


class _Clock:
    def __init__(self) -> None:
        self.now = CLOCK

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(0.0, seconds)


class _Game(WindowFinder, FrameSource, Permissions):
    """The made game of a case. Its own frames are grey: what a picture shows matters only where the case names one."""

    def __init__(self, given: Mapping[str, Any], clock: _Clock) -> None:
        self.script, self.permitted, self.present = list(given.get("script", ())), given.get("permitted", True), given.get("present", True)
        self.clock, self.size = clock, (32, 24)

    def _window(self) -> GameWindow:
        return GameWindow(id=7, owner="wine", title="MapleStory", screen=Rect(100, 50, *self.size), drawing=Size(*self.size))

    def find_game_window(self) -> GameWindow | None:
        if self.script and self.script[0] == "gone":
            self.script.pop(0)
            return None
        return self._window() if self.present else None

    def refresh(self, window: GameWindow) -> GameWindow | None:
        if not self.present or self.script and self.script[0] == "gone":
            return None
        if self.script and isinstance(self.script[0], list):
            self.size = tuple(self.script[0])
        elif self.script and isinstance(self.script[0], dict):
            self.size = pictures.read(ROOT / self.script[0]["picture"]).shape[1::-1]
        return self._window()

    def grab(self, window: GameWindow, timeout: float) -> CaptureResult:
        what = self.script.pop(0) if self.script else "frame"
        if what == "stop":
            raise KeyboardInterrupt
        if what == "minimized":
            return CaptureResult.failed(CaptureReason.MINIMIZED)
        if isinstance(what, dict):
            pixels = pictures.read(ROOT / what["picture"])
            self.size = pixels.shape[1::-1]
        else:
            if isinstance(what, list):
                self.size = tuple(what)
            pixels = pictures.np.full((self.size[1], self.size[0], 3), 128, pictures.np.uint8)
        return CaptureResult.of(Frame(pixels=pixels, time=self.clock(), window=self._window()))

    def close(self) -> None:
        pass

    def missing(self) -> str | None:
        return None if self.permitted else "allow Screen Recording for the test terminal"


def _put(folder: Path, files: Mapping[str, Any]) -> None:
    for name, what in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if "folder" in what:
            path.mkdir(exist_ok=True)
        elif "text" in what:
            path.write_text(what["text"].replace("{folder}", folder.as_posix()), encoding="utf-8", newline="")
        elif "hex" in what:
            path.write_bytes(bytes.fromhex(what["hex"]))
        elif "picture" in what:
            shutil.copyfile(ROOT / what["picture"], path)
        else:
            answers_market._made(path, what["database"])


def _state(folder: Path) -> dict[str, bytes | None]:
    return {path.relative_to(folder).as_posix(): path.read_bytes() if path.is_file() else None for path in sorted(folder.rglob("*"))}


def _plain(text: str, folder: Path) -> str:
    """What is printed, without what depends on this computer."""
    for form in (str(folder), folder.as_posix()):
        text = text.replace(form, "{folder}")
    parts = text.split("{folder}")
    for number, part in enumerate(parts[1:], 1):  # the names behind the folder, up to the first space, colon or quote
        end = next((at for at, letter in enumerate(part) if letter in " :'\",;\n"), len(part))
        parts[number] = part[:end].replace("\\", "/") + part[end:]
    return "{folder}".join(parts).replace(leafpeek.__version__, "{version}")


def _written(name: str, content: bytes | None, given: Mapping[str, Any]) -> Any:
    if content is None:
        return {"folder": True}
    if name.endswith(".png"):
        pixels = pictures.cv2.imdecode(pictures.np.frombuffer(content, pictures.np.uint8), pictures.cv2.IMREAD_COLOR)
        said: dict[str, Any] = {"size": [pixels.shape[1], pixels.shape[0]]}
        for one in given:
            if (same := pictures.read(ROOT / one)).shape == pixels.shape and (same == pixels).all():
                said["same as"] = one
        return said
    lines = content.decode("utf-8").replace("\r\n", "\n").split("\n")  # Python ends lines on Windows with both; that is no part of an answer
    if name.endswith(recording.ENTRIES_FILE) and lines[0].startswith("{"):
        header = json.loads(lines[0])
        for key, word in (("created", "{time}"), ("platform", "{system}"), ("os", "{details}"), ("leafpeek", "{version}")):
            if key in header and header[key] not in ("made", "0.2.0"):  # what a case gave itself stays
                header[key] = word
        lines[0] = json.dumps(header, ensure_ascii=False)
    return {"text": "\n".join(lines)}


def answered(case: Mapping[str, Any]) -> Case:
    """The case with Python's answer. Everything that a command asks of the computer is given: the folder, the clocks and the game."""
    clock = _Clock()
    game = _Game(case.get("game", {}), clock)
    out, err = io.StringIO(), io.StringIO()
    words, fails = True, ""

    def by_clock(function: Any) -> Any:
        return lambda *given, **named: function(*given, **{**named, "clock": clock, "out": sys.stdout, **({} if function is follow_doctor else {"sleep": clock.sleep})})

    follow_doctor = doctor.doctor
    old_follow = following._follow

    class Line:  # the thread that reads what is typed: here it has read everything before the command goes on
        def __init__(self, target: Any, args: tuple, daemon: bool) -> None:
            self.start = lambda: target(*args)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as made:
        folder = Path(made).resolve()
        (folder / "data").mkdir()
        (folder / "work").mkdir()
        _put(folder, case.get("files", {}))
        before, was = _state(folder), os.getcwd()
        data._chosen.clear()
        with (mock.patch.dict(os.environ, {"LEAFPEEK_DATA": str(folder / "data"), "COLUMNS": "200", "NO_COLOR": "1"}),
              mock.patch.object(platform, "current", lambda: platform.Platform(windows=game, frames=game, permissions=game)),
              mock.patch.object(platform, "prepare_process", lambda: None),
              mock.patch.object(doctor, "here", lambda: "windows"),
              mock.patch.object(web_page, "listen", _started), mock.patch.object(browser_share, "Share", _started), mock.patch.object(page_link, "PageLink", _started),
              mock.patch.object(record, "record", by_clock(record.record)), mock.patch.object(doctor, "doctor", by_clock(doctor.doctor)),
              mock.patch.object(record, "threading", types.SimpleNamespace(Thread=Line)),
              mock.patch.object(following, "_follow", lambda source, show, _, duration, *rest: old_follow(source, show, sys.stdout, duration, clock, clock.sleep, *rest[2:])),
              mock.patch.object(following, "LocalCapture", _capture(clock)),
              mock.patch.object(price, "time", types.SimpleNamespace(time=lambda: case.get("now", 0.0))),
              mock.patch.object(sys, "stdin", io.StringIO("".join(line + "\n" for line in case.get("typed", ())))),
              contextlib.redirect_stdout(out), contextlib.redirect_stderr(err)):
            with _printers_at(clock):
                try:
                    os.chdir(folder / "work")
                    code = cli.main([word.replace("{folder}", folder.as_posix()) for word in case["command"]])
                except SystemExit as error:  # Python's own reader of arguments
                    code, words = error.code or 0, False
                except Exception as error:  # noqa: BLE001 - what a player sees then is Python's traceback
                    code, fails = 1, type(error).__name__
                finally:
                    os.chdir(was)
                    data._chosen.clear()
        after = _state(folder)
        given = sorted({one["picture"] for one in [*case.get("files", {}).values(), *case.get("game", {}).get("script", ())] if isinstance(one, dict) and "picture" in one})
        files = {name: _written(name, after[name], given) if name in after else None for name in sorted(before.keys() | after.keys())
                 if name not in after or name not in before or before[name] != after[name]}
        answer: Case = {"exit": code}
        if words and case["command"] or case["command"] == ["--version"]:
            answer |= {name: _plain(said.getvalue(), folder).split("\n")[:-1] for name, said in (("out", out), ("err", err)) if said.getvalue()}
        else:
            answer |= {"words": False} | {name: bool(said.getvalue()) for name, said in (("out", out), ("err", err))}
        if fails:
            answer["fails"] = fails
        if files:
            answer["files"] = files
    return {**{key: value for key, value in case.items() if key != "answer"}, "answer": answer}


def _capture(clock: _Clock) -> Any:
    real = following.LocalCapture
    return lambda chosen, rate, _: real(chosen, rate, clock)


@contextlib.contextmanager
def _printers_at(clock: _Clock) -> Iterator[None]:
    """`read` and `events` took standard output and the clock for their defaults when they were loaded: they get those of the case."""
    from leafpeek.tools import events, read

    def now(function: Any, game: bool) -> Any:
        return lambda *given, **named: function(*given, **{**named, "out": sys.stdout, **({"clock": clock, "sleep": clock.sleep} if game else {})})

    with (mock.patch.object(read, "read_recording", now(read.read_recording, False)), mock.patch.object(read, "read_game", now(read.read_game, True)),
          mock.patch.object(events, "events_of_recording", now(events.events_of_recording, False)), mock.patch.object(events, "events_of_game", now(events.events_of_game, True))):
        yield


def read(path: Path = BOOK) -> list[Case]:
    with gzip.open(path, "rt", encoding="utf-8") as file:
        return [json.loads(line) for line in file][1:]


def refuse_names(case: Mapping[str, Any]) -> None:
    """The sellers and titles in the databases of the case are the made-up ones."""
    for what in case.get("files", {}).values():
        if "database" in what:
            answers_market.refuse_real_names({"evening": case["case"], "database": what["database"]}, ())


def write(cases: Iterable[Mapping[str, Any]], path: Path = BOOK) -> None:
    lines: list[Any] = [{"book": "commands", "format": FORMAT}]
    for case in cases:
        refuse_names(case)
        lines.append(answered(case))
    if len({line["case"] for line in lines[1:]}) < len(lines) - 1:
        raise ValueError("two cases have one name")
    text = "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n" for line in lines)
    path.write_bytes(gzip.compress(text.encode(), 9, mtime=0))


def differences(cases: Iterable[Mapping[str, Any]]) -> Iterator[str]:
    for case in cases:
        now = json.loads(json.dumps(answered(case)["answer"]))
        if now != case["answer"]:
            yield f"{case['case']}: {', '.join(sorted(name for name in {*now, *case['answer']} if now.get(name) != case['answer'].get(name)))}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("check", "write"))
    logging.disable()
    if parser.parse_args().do == "write":
        import answers_commands_made

        write(answers_commands_made.cases())
        print(f"{len(read())} cases, {BOOK.stat().st_size / 1000:.0f} kB")
        return 0
    cases = read()
    found = list(differences(cases))
    print(*found, f"{len(cases)} cases, {len(found)} differ", sep="\n")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
