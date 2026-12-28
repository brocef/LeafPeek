"""What the program does round the drawing: following the game's window (the class `Overlay` in leafpeek/overlay.py), and LeafPeek's own controls on its web page (leafpeek/host/own_controls.py)."""

from __future__ import annotations

import random
from collections.abc import Iterator
from pathlib import PurePosixPath
from types import SimpleNamespace
from typing import Any
from unittest import mock

from leafpeek import overlay
from leafpeek.host import own_controls
from leafpeek.host.own_controls import OwnControls
from leafpeek.platform.base import GameWindow, Rect, Size

from .hiding import Case
from .made import shapes


def _own_controls(started_with: str, attached: bool, clips: bool, steps: list[dict[str, Any]]) -> list[Any]:
    """The controls through what a page asks and what the program's loop does. A refusal is its sentence."""
    clock = SimpleNamespace(now=0.0)
    notes: list[str] = []
    seen: dict[str, Any] = {}
    refused = {"capture": False, "open": None}
    meanwhile: list[Any] = []

    def settings_file(owner: str) -> str:
        if owner not in ("core", "tracker"):
            raise KeyError(owner)
        return "x"

    def capture(note: str) -> None:
        seen["capture"] = True
        if meanwhile:  # a page asks this while the capture is taken
            try:
                controls.ask(meanwhile[0], True)
                said: Any = notes[0]
            except ValueError as refusal:
                said = {"refused": str(refusal)}
            seen["meanwhile"] = [said, controls.view(True)]
        if refused["capture"]:
            raise RuntimeError("no")

    def where(what: str, owner: str) -> Any:
        seen["open"].append([what, owner])
        if refused["open"] == "fails":
            raise RuntimeError("no")
        return "It is over there." if refused["open"] == "a sentence" else SimpleNamespace()

    def opener(target: Any, report: Any) -> None:
        if refused["open"] == "a report":
            report("The program did not start.")

    pictures = SimpleNamespace(captured=("", -1.0), capture=capture)
    controls = OwnControls(started_with, lambda: clock.now)
    host = SimpleNamespace(settings_file=settings_file, folder=PurePosixPath("/data"))
    if attached:
        controls.attach(host, SimpleNamespace(where=where), pictures if clips else None, opener)  # type: ignore[arg-type]
    found = []
    with mock.patch.object(own_controls.log, "info", lambda text, *more: notes.append(text % more)), mock.patch.object(own_controls.log, "exception", lambda *_: None), \
            mock.patch.object(own_controls.logs, "shown", str), mock.patch.object(own_controls.leafpeek, "__version__", "1.2.3"):
        for step in steps:
            clock.now = step["now"]
            pictures.captured = (step["captured"][0], step["captured"][1])
            answer: Any = None
            seen.clear()
            seen |= {"capture": False, "open": []}
            notes.clear()
            try:
                match step["do"]:
                    case ["ask", message, here]:
                        controls.ask(message, here)
                        answer = notes[0]
                    case ["step", failed, opens, *meanwhile]:
                        refused |= {"capture": failed, "open": opens}
                        controls.step()
                        answer = [seen["capture"], seen["open"], *seen.get("meanwhile", [])]
                    case ["stop"]:
                        controls.stop()
                    case ["pass_on"]:
                        controls.pass_on(lambda _: None, {})
            except ValueError as refusal:
                answer = {"refused": str(refusal)}
            found.append([answer, controls.stopping, controls.view(True), controls.view(False)])
    return found


def _over_the_game(log_words: bool, placed: bool, steps: list[dict[str, Any]]) -> list[Any]:
    """The overlay through several drawings on a made canvas, which keeps what it is asked."""
    told: list[Any] = []
    step: dict[str, Any] = {}

    def window(given: list[float] | None) -> GameWindow | None:
        return None if given is None else GameWindow(id=1, owner="a", title="b", screen=Rect(*given[:4]), drawing=Size(int(given[4]), int(given[5])))

    def look(way: str) -> GameWindow | None:
        told.append(way)
        return window(step["window"])

    def show(on: GameWindow, given: list[Any]) -> None:
        drawn = shapes(given)
        if step["draws"] == ["below 0"]:  # Rust writes the sizes in other brackets
            drawn[0]["text"] = drawn[0]["text"].split(": (")[0]
        told.append(["show", float(on.screen.x), on.drawing.width, drawn])

    def measured(text: str, size: float, face: str, weight: int, scale: float) -> float:
        told.append(["measure", text, size, face, weight, scale])
        return size * len(text) * scale

    canvas = SimpleNamespace(show=show, hide=lambda: told.append("hide"), measure=measured, pointer=lambda: step["pointer"])
    windows = SimpleNamespace(find_game_window=lambda: look("find"), refresh=lambda _: look("refresh"), backing_scale=lambda _: step["backing"])

    def place(on: GameWindow, scale: float | None) -> GameWindow:
        told.append(["place", scale])
        return GameWindow(id=1, owner="a", title="b", screen=Rect(on.screen.x - 5, on.screen.y - 20, on.screen.width, on.screen.height), drawing=Size(on.drawing.width * 2, on.drawing.height * 2))

    def draw() -> list[Any]:
        match step["draws"]:
            case ["fails", text]:
                raise ValueError(text)
            case ["two dialogs"]:
                return [overlay.Dialog(0, 0, 5, 5), overlay.Dialog(1, 1, 5, 5)]
            case ["one dialog"]:
                return [overlay.Dialog(0, 0, 5, 5)]
            case ["below 0"]:
                return [overlay.Dot(1, 2, -3)]
            case _:
                width, at = over.measure("LeafPeek", 12.0, face="mono", weight=500), over.pointer()
                return [overlay.Text(1.5, 2, f"{at is not None}", size=12), overlay.Box(*(at or (0, 0)), width, 5)]

    over = overlay.Overlay(draw, platform=SimpleNamespace(windows=windows, overlay=lambda: canvas), place=place if placed else None, log_words=log_words)  # type: ignore[arg-type]
    logged: list[Any] = []
    found = []
    with mock.patch.object(overlay.log, "exception", lambda *_: logged.append(True)), mock.patch.object(overlay.log, "error", lambda *_: logged.append(True)):
        for step in steps:  # noqa: B007
            told, logged[:] = [], []
            over.step(step["now"])
            found.append({"told": told, "logged": bool(logged)})
    return found


ASKED = {"own_controls": _own_controls, "over_the_game": _over_the_game}

# ---------------------------------------------------------------------------------------------------------------------------- the cases


def _message(chance: random.Random) -> Any:
    do = chance.choice(["capture", "capture", "capture", "cancel_capture", "open", "open", "open", "shut_down", "dance", None, ["open"]])
    message: dict[str, Any] = {"type": "control", "do": do}
    if do == "capture":
        message["delay"] = chance.choice([0, 0, 1, 3, 30, 31, -1, 2.0, True, None, "3"])
    if do == "open":
        message |= {"what": chance.choice(["logs", "configure", "screenshots", "report", 5]), "owner": chance.choice(["core", "core", "tracker", "nobody's", "it's \"x\"", 3])}
    if chance.random() < 0.05:
        message["more"] = 1
    if chance.random() < 0.05:
        del message[chance.choice(list(message))]
    return message


def _random_controls(chance: random.Random) -> Case:
    now, steps, captured = 100.0, [], ["", -1.0]
    for _ in range(chance.randrange(2, 14)):
        now += chance.choice([0, 0.1, 0.5, 1, 2.9, 10])
        roll = chance.random()
        if roll < 0.2:
            captured = [chance.choice(["saving capture-1", "saved capture-1 (12 pictures)", "there is no picture of the game to save", "saved", "savings"]), now if chance.random() < 0.6 else captured[1]]
        do = ["ask", _message(chance), chance.random() < 0.93] if roll < 0.6 else ["step", chance.random() < 0.25, chance.choice([None, "fails", "a sentence", "a report"])] if roll < 0.96 else chance.choice([["stop"], ["pass_on"]])
        steps.append({"now": now, "captured": captured, "do": do})
    return "own_controls", "", {"started_with": "leafpeek run", "attached": chance.random() < 0.95, "clips": chance.random() < 0.85, "steps": steps}


def _random_overlay(chance: random.Random) -> Case:
    now, steps, window = 0.0, [], None
    for _ in range(chance.randrange(1, 14)):
        now += chance.choice([0.1, 0.1, 1, 2, 2.5])
        if chance.random() < 0.4:
            window = chance.choice([None, [10, 20, 1024, 768, 1024, 768], [10.5, -20, 512, 384, 1024, 768], [0, 0, 0, 0, 0, 0]])
        draws = chance.choice([["well"], ["well"], ["well"], ["fails", chance.choice(["no", "it's <not> right"])], ["fails", "no"], ["two dialogs"], ["below 0"]])
        steps.append({"now": now, "window": window, "backing": chance.choice([None, 1, 2]), "pointer": chance.choice([None, [30.5, 40]]), "draws": draws})
    return "over_the_game", "", {"log_words": True, "placed": chance.random() < 0.4, "steps": steps}


def random_cases(chance: random.Random, count: int) -> Iterator[Case]:
    for number in range(count):
        function, _, arguments = _random_controls(chance) if number % 2 else _random_overlay(chance)
        yield function, f"random {number}", arguments


def cases() -> Iterator[Case]:
    yield from random_cases(random.Random(2), 130)
