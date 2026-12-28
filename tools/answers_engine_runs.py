"""Writes what Python's whole engine says while it follows pictures, one observation after the other: the events, the values, where the readers looked, how
reading goes, what it asks its sender for, how often it wants pictures, and its lines for the log.

    python tools/answers_engine_runs.py pictures     draws the made screens of whole stories: rust/books/pictures/story-*.png
    python tools/answers_engine_runs.py write        over the made pictures and those of tests/fixtures: rust/books/engine_runs.jsonl
    python tools/answers_engine_runs.py check        says whether Python still gives the answers of that book, and writes nothing
    python tools/answers_engine_runs.py many <file> [--first 0] [--runs 40] [--steps 80]
                                                     more of them, for a comparison that is too large to be kept
    python tools/answers_engine_runs.py kept [--steps 40]
                                                     over the recorded pictures of the data folder: rust-books/engine_runs.jsonl there. They show the names of
                                                     players, so that book stays there and only counts are printed

`leafpeek-dev engine <book> --pictures <folder>` compares. A line is one run; a step names a picture by its path, and what else the observation has."""

from __future__ import annotations

import argparse
import dataclasses
import json
import logging
import random
import sys
import tempfile
from collections.abc import Iterable, Iterator
from functools import cache, lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(Path(__file__).resolve().parent)]

import numpy as np  # noqa: E402
from answers import LETTERS, head, line, write, written  # noqa: E402
from answers_engine import changes, events_of, number, parts_from, state_after_values, times  # noqa: E402
from answers_engine_learning import Folder, folder_of, write_folder  # noqa: E402

from leafpeek.builtin import player_shop, slots  # noqa: E402
from leafpeek.engine import analysis  # noqa: E402
from leafpeek.engine.asking import Asking  # noqa: E402
from leafpeek.engine.inputs import FrameInput, Observation  # noqa: E402
from leafpeek.engine.loop import Engine  # noqa: E402
from leafpeek.frames import data, pictures  # noqa: E402
from leafpeek.frames.parts import Parts  # noqa: E402
from leafpeek.host import logs  # noqa: E402
from leafpeek.platform.base import CaptureReason, GameWindow, Rect, Size  # noqa: E402
from leafpeek.tables.seen import SeenItems  # noqa: E402

BOOK = ROOT / "rust" / "books" / "engine_runs.jsonl"
KIND = "engine_runs"
REASONS = [reason.value for reason in CaptureReason]


class Input(FrameInput):
    """Has no pictures of its own: they are handed to `Engine.process`. It keeps how many a second were asked for."""

    def __init__(self, system: str | None) -> None:
        self.pictures_from, self.asked = system, []

    def now(self) -> float:
        return 0.0

    def next(self, stopped: Any) -> None:
        return None

    def hurry(self, rate: float | None) -> None:
        self.asked.append(None if rate is None else written(float(rate)))


class Lines(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.INFO)
        self.said: list[list[str]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.said.append([record.levelname.lower(), logs.Lines._part(record), record.getMessage()])


@lru_cache(maxsize=64)
def pixels_of(path: Path) -> np.ndarray:
    pixels = pictures.read(path)
    if pixels is None:
        raise SystemExit("a picture of the book cannot be read")
    return pixels


def sent(pixels: np.ndarray, parts: Parts | None) -> np.ndarray:
    """The picture as the engine gets it: black beside the places that were sent."""
    if parts is None or parts.places is None:
        return pixels
    found, times_, (down, across) = np.zeros_like(pixels), 1 if parts.start is None else 2, parts.start or (0, 0)
    for x, y, width, height in parts.places.values():
        area = np.s_[down + times_ * y:down + times_ * (y + height), across + times_ * x:across + times_ * (x + width)]
        found[area] = pixels[area]
    return found


class Run:
    """The engine at work, told the steps of a run one by one."""

    def __init__(self, root: Path, browser: bool, system: str | None, items: Path) -> None:
        """`items`: the folder of learned items, which a browser's pictures are only named by and the others add to."""
        self.root, self.asking, self.input, self.lines = root, Asking(), Input(system), Lines()
        self.items = items
        self.engine = Engine(frames=self.input, browser=browser, learn=None if browser else items, learned=items, asking=self.asking)
        self.values: dict[str, Any] = {}
        self.looked: dict[str, Any] = {}
        self.time = 0.0
        player_shop._refusals.__init__()
        player_shop._now = lambda: self.time
        analysis._told.clear()

    def step(self, step: dict[str, Any]) -> dict[str, Any]:
        self.time = time = number(step["time"])
        if "items" in step:
            write_folder(self.items, step["items"])
        if "need" in step:
            self.engine._need(step["need"])
        parts, pixels, window = parts_from(step.get("parts")), None, None
        if step.get("picture") is not None:
            pixels = pixels_of(self.root / step["picture"])
            height, width = pixels.shape[:2]
            window = GameWindow(step["window"], "wine", "MapleStory", Rect(0, 0, width, height), Size(width, height))
            if parts is None:
                self.asking.taken("P", (width, height))
            else:
                self.asking.taken("whole" if parts.places is None else "part")
            pixels = sent(pixels, parts)
        reason = None if pixels is not None else CaptureReason(step["reason"])
        log = logging.getLogger("leafpeek")
        level = log.level
        log.setLevel(logging.INFO)
        log.addHandler(self.lines)
        try:
            events = self.engine.process(Observation(time, window, pixels, reason, step.get("again", False), parts, step.get("surface")))
        finally:
            log.removeHandler(self.lines)
            log.setLevel(level)
        state = self.engine.state
        said, self.values = state_after_values(state.snapshot(), self.values)
        asks = self.asking.current(time)
        now = {field.name: getattr(state._looked, field.name) for field in dataclasses.fields(state._looked)}
        now = {name: written(it) for name, it in now.items()} | {"areas": [[name, written(area)] for name, area in now["areas"].items()]}
        reading = [state.reading.state, state.reading.reason.value if state.reading.reason else None, state.reading.per_second]
        answer = {"events": events_of(events), "values": said, "looked": changes(self.looked, now), "reading": reading,
                  "times": written([state.picture_time, state.new_picture_time]), "asks": written(asks), "hurry": self.input.asked, "log": [[level, part, text.replace(str(self.items), "/items")] for level, part, text in self.lines.said]}
        self.looked, self.input.asked, self.lines.said = now, [], []
        return answer


@cache
def learned_by_another() -> list[Folder]:
    """What a `leafpeek run` beside it writes: a name for the one item of the story that no table has, then for the other, and a damaged list."""
    from test_learning import made as item

    found: list[Folder] = []
    with tempfile.TemporaryDirectory() as folder:
        items = SeenItems(Path(folder))
        for number, name in (1, "Odd Leaf"), (2, "Odd Stone"):
            items.picture(slots.fingerprint(item(number)), item(number), name)
            items.save()
            found.append(folder_of(Path(folder)))
    return [*found, {"seen.json": "[1, 2"}, {"seen.json": "[1, 2]"}]


def answers(run: dict[str, Any], root: Path) -> list[Any]:
    with tempfile.TemporaryDirectory() as folder:
        at_work = Run(root, run["browser"], run["from"], Path(folder) / "items")
        return [at_work.step(step) for step in run["steps"]]


def made(case: str, rng: random.Random, scenes: list[list[str]], root: Path, browser: bool, system: str, length: int) -> dict[str, Any]:
    """A run through some of these scenes, each some pictures that belong together. What its engine asks for is what comes as parts."""
    run = {"case": case, "browser": browser, "from": system, "steps": []}
    with tempfile.TemporaryDirectory() as folder:
        at_work, answer = Run(root, browser, system, Path(folder) / "items"), []
        window, scene, places, shown = 7, rng.choice(scenes), {}, None
        for time in times(rng):
            if len(answer) == length:
                break
            step: dict[str, Any] = {"time": written(time)}
            if rng.random() < 0.02:
                step["need"] = rng.choice([None, ["status_bar"], ["status_bar", "minimap"], ["status_bar", "inventory", "descriptions"]])
            if browser and rng.random() < 0.03:
                step["items"] = rng.choice(learned_by_another())
            if rng.random() < 0.06:
                step["reason"] = rng.choice([*REASONS, "failed", "timed_out"])
            else:
                if rng.random() < 0.03:
                    window = rng.choice([7, 8])
                if rng.random() < 0.15:
                    scene = rng.choice(scenes)
                again = shown is not None and rng.random() < 0.2
                if again:
                    pass
                elif shown not in scene:
                    shown = scene[0] if "story-" in scene[0] else rng.choice(scene)
                elif "story-" in shown and rng.random() < 0.6:
                    shown = scene[(scene.index(shown) + 1) % len(scene)]  # what is told goes on
                elif rng.random() < 0.5:
                    shown = rng.choice(scene)
                step |= {"picture": shown, "window": window}
                if again:
                    step["again"] = True
                size = pixels_of(root / shown).shape[1::-1]
                badge = at_work.engine.state.areas().get("level_badge")
                same = at_work.asking._size == size and at_work.asking.scale is not None and badge is not None
                if same and rng.random() < 0.5:
                    start = None if at_work.asking.scale == 1 else [badge.down, badge.across]
                    step["parts"] = {"start": start, "exact": badge.exact, "places": {name: list(at) for name, at in places.items()} if places and rng.random() < 0.7 else None}
                if rng.random() < 0.1:
                    step["surface"] = rng.choice(["window", "monitor"])
            run["steps"].append(step)
            answer.append(at_work.step(step))
            if answer[-1]["asks"] is not None:
                places = at_work.asking.named(answer[-1]["asks"]["number"]) or {}
    return run | {"answer": answer}


def on_one_colour(pixels: np.ndarray, noise: np.ndarray, grey: int = 90) -> np.ndarray:
    """The picture without the noise that a test drew it on, which makes files of 2 MB."""
    return np.where((pixels == noise).all(axis=2, keepdims=True), np.uint8(grey), pixels)


def stories() -> Iterator[tuple[str, str, np.ndarray]]:
    """Made screens that belong together, as the tests of the engine have them: the story's name, how it comes (`own` or `sent`), and the picture."""
    from chrome_like import chrome_like
    from login_screens import channels, characters, login
    from parts_pictures import INVENTORY_AT, WITH_A_DESCRIPTION, WITH_A_PLAYER_SHOP, WITH_AN_NPC_SHOP, WITH_THE_CHANNELS, paste, scene
    from test_before_play import noise
    from test_descriptions import shop_frame
    from test_learning import inventory_with
    from test_learning import made as item

    base = ("status_bar", "gain_messages", "minimap")
    one, more = "You received EXP (+100)", "You have gained mesos (+1380)"
    story = [scene(base, exp="244,913[75.53%]", messages=()), scene(base, exp="245,013[75.56%]", messages=(one,)), scene(base, exp="245,113[75.59%]", messages=(more, one)),
             scene(WITH_A_PLAYER_SHOP, exp="245,113[75.59%]", messages=()), scene(WITH_AN_NPC_SHOP, exp="245,113[75.59%]", messages=()),
             scene(WITH_A_DESCRIPTION, exp="245,113[75.59%]", messages=()), scene(WITH_THE_CHANNELS, exp="245,113[75.59%]", messages=()), scene((), exp=None)]
    unknown = scene(base, exp="245,113[75.59%]", messages=())
    paste(unknown, inventory_with(item(1), item(2))[50:326, 100:294], INVENTORY_AT)
    story.append(unknown)
    for pixels in story:
        yield "panels", "own", pixels
    for pixels in story[:3]:
        yield "doubled", "own", pixels.repeat(2, 0).repeat(2, 1)
    for pixels in (story[0], story[3], story[6], unknown):
        yield "panels", "sent", chrome_like(pixels.repeat(2, 0).repeat(2, 1))
    for name in ("Blue Cap", "Pink Bow"):  # descriptions in a Mac's letters, which cannot be read with those of Windows: rust/engine/tests/samples.rs
        pixels, behind = shop_frame(["Opal", name], name=name), np.random.default_rng(3).integers(0, 120, (720, 1280, 3), np.uint8)
        yield "samples", "own", on_one_colour(pixels, behind, 0)  # grey 90 is much like a description's own colour
    behind = noise()
    entering = [login(), channels(), channels(27), channels(27, True), characters("channels"), characters(), scene(("status_bar", "minimap"), size=(1366, 768))]
    entering = [on_one_colour(pixels, behind) for pixels in entering]
    for way, some in ("own", entering), ("sent", entering[1::2] + entering[-1:]):
        for pixels in some:
            yield "entering", way, pixels if way == "own" else chrome_like(pixels)


def draw() -> None:
    from leafpeek.frames.pictures import write as write_picture

    numbers: dict[tuple[str, str], int] = {}
    for story, way, pixels in stories():
        numbers[story, way] = number = numbers.get((story, way), -1) + 1
        write_picture(ROOT / "rust" / "books" / "pictures" / f"story-{story}-{number:03}-{way}-{'windows' if story == 'samples' else 'mac'}.png", pixels)
    print(sum(numbers.values()) + len(numbers), "pictures")


def by_computer(names: Iterable[tuple[str, bool, str]]) -> dict[tuple[bool, str], list[list[str]]]:
    """The scenes of each way that pictures come: through a browser or not, and from which computer."""
    found: dict[tuple[bool, str], dict[str, list[str]]] = {}
    for name, browser, system in names:
        kind = Path(name).stem.rsplit("-", 3)[0] if "/pictures/" in name else str(Path(name).parent)
        found.setdefault((browser, system), {}).setdefault(kind, []).append(name)
    # A story is as likely as all the other scenes of its way together: in it the most happens.
    return {way: [*(all_ := list(scenes.values())), *[one for one in all_ if "story-" in one[0] for _ in range(max(1, len(all_) // 2))]] for way, scenes in found.items()}


def made_scenes() -> dict[tuple[bool, str], list[list[str]]]:
    drawn = [(path.relative_to(ROOT).as_posix(), path.stem.split("-")[-2] == "sent", path.stem.split("-")[-1]) for path in sorted((ROOT / "rust/books/pictures").glob("*.png"))]
    cut = [path for path in sorted((ROOT / "tests" / "fixtures").rglob("*.png")) if not path.name.endswith(".untracked.png") and min(pixels_of(path).shape[:2]) >= 200]
    return by_computer([*drawn, *((path.relative_to(ROOT).as_posix(), False, "windows" if "windows" in path.as_posix() else "mac") for path in cut)])


def of_the_made(first: int, runs: int, length: int) -> Iterator[dict[str, Any]]:
    ways = sorted(made_scenes().items())
    for seed in range(first, first + runs):
        (browser, system), scenes = ways[seed % len(ways)]
        yield made(f"{'sent' if browser else 'own'} {system} {seed}", random.Random(f"run {seed}"), scenes, ROOT, browser, system, length)


def of_the_kept(length: int) -> Iterator[dict[str, Any]]:
    """The recorded pictures in their order, a run for each piece of a folder: with their own pauses, some sent again and some in parts."""
    from compare_reader import kept_pictures

    folder, count = data.leafpeek_folder(), 0
    for one in kept_pictures(folder):
        scenes: dict[tuple[str, str], list[str]] = {}
        for path, computer in one.pictures:
            scenes.setdefault((path.parent.as_posix(), computer), []).append(path.relative_to(folder).as_posix())
        for (_, computer), names in scenes.items():
            count += 1
            rng = random.Random(f"kept {count}")
            begin = rng.randrange(max(1, len(names) - length))
            yield in_order(f"kept {count}", rng, names[begin:begin + length], folder, one.browser, computer)


def in_order(case: str, rng: random.Random, names: list[str], root: Path, browser: bool, system: str) -> dict[str, Any]:
    run = {"case": case, "browser": browser, "from": system, "steps": []}
    time = 0.0
    for name in names:
        time += rng.choice([0.25, 0.25, 0.25, 0.5, 1.0])
        run["steps"].append({"time": written(time), "picture": name, "window": 7})
        if rng.random() < 0.15:
            time += 0.25
            run["steps"].append({"time": written(time), "picture": name, "window": 7, "again": True})
    return run | {"answer": answers(run, root)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=("pictures", "write", "check", "many", "kept"))
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--runs", type=int, default=40)
    parser.add_argument("--steps", type=int, default=80)
    given = parser.parse_args()
    if given.what == "pictures":
        draw()
        return
    if given.what == "check":
        with BOOK.open(encoding="utf-8") as book:
            runs = [json.loads(text) for text in list(book)[1:]]
        different = [run["case"] for run in runs if json.loads(json.dumps(answers(run, ROOT))) != run["answer"]]
        print(f"{len(runs)} runs, {len(different)} with another answer", *different[:5], sep="\n")
        raise SystemExit(1 if different else 0)
    file, runs = {"write": lambda: (BOOK, of_the_made(0, 8, 40)), "many": lambda: (given.file, of_the_made(given.first, given.runs, given.steps)),
                  "kept": lambda: (data.leafpeek_folder() / "rust-books" / "engine_runs.jsonl", of_the_kept(given.steps))}[given.what]()
    print(write(file, (text for part in ([head(KIND)], map(line, runs)) for text in part)), "runs")


if __name__ == "__main__":
    main()
