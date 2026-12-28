"""The part of `tools/answers_engine.py` with pictures: what is learned while playing, what a browser's pictures are named by, and the samples of letters.

- `engine_learner`: a `Learner` with its `SeenItems`, both on one folder; after each step what is new, the inventory, and the files that changed
- `engine_learned`: a `LearnedPictures` on a folder that changes, and `name_learned` with it
- `engine_pointing`: `Pointing`
- `engine_samples`: `Samples` and `ValueSamples`

The folder's files at the beginning, and each picture once, stand in the arguments; a step names a picture by its number."""

from __future__ import annotations

import hashlib
import json
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import numpy as np
from answers import read_back
from answers_packed import plain, written

from leafpeek.builtin import descriptions, inventory, shop
from leafpeek.engine import learning, loop
from leafpeek.engine import samples as samples_module
from leafpeek.engine.analysis import ReadArea
from leafpeek.engine.learning import Learner, Pointing
from leafpeek.engine.samples import Samples, ValueSamples
from leafpeek.engine.state import Event
from leafpeek.extend import Reading
from leafpeek.frames import pictures as picture_files
from leafpeek.tables import seen as seen_module
from leafpeek.tables.seen import LearnedPictures, SeenItems

NOW = "2026-01-02T03:04:05+00:00"
TESTS = ("test_learning", "test_items", "test_inventory", "test_shared_pictures", "test_party_quest_reading", "test_browser_cooldown", "test_curly_apostrophe", "test_game_tables",
         "test_windows_bold", "test_samples")
WITHOUT = "not never_read_short and not read_shorter and not cleared_kept_picture"  # they are about the readers, and take minutes
Folder = dict[str, Any]


def folder_of(folder: Path) -> Folder:
    """The list and the pictures of a folder, each file as text or by its bytes."""
    found: Folder = {}
    if folder.is_dir():
        for path in sorted(folder.iterdir()):
            if path.is_file() and (path.name == "seen.json" or path.suffix == ".png"):
                data = path.read_bytes()
                try:
                    found[path.name] = data.decode("utf-8")
                except UnicodeDecodeError:
                    found[path.name] = written(np.frombuffer(data, np.uint8))
    return found


def write_folder(folder: Path, files: Folder) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, told in files.items():
        path = folder / name
        if told is None:
            path.unlink()
        else:
            path.write_bytes(told.encode("utf-8") if isinstance(told, str) else read_back(plain(told)).tobytes())


def contents(folder: Path) -> Folder:
    """The files as they are compared: a picture by its pixels, since two programs pack them otherwise."""
    found: Folder = {}
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            name = path.relative_to(folder).as_posix()
            found[name] = written(picture_files.read(path)) if path.suffix == ".png" else path.read_text(encoding="utf-8", errors="replace")
    return found


def changes(before: Folder, now: Folder) -> Folder:
    return {name: it for name, it in now.items() if before.get(name) != it} | {name: None for name in before.keys() - now.keys()}


# Reading back


def values_from(told: Any) -> Any:
    kind, its = next(iter(told.items()))
    its = read_back(plain(its))

    def tuples(value: Any) -> Any:
        return tuple(tuples(one) for one in value) if isinstance(value, list) else value

    def make(what: type, fields: Mapping[str, Any]) -> Any:
        return what(**{name: tuples(one) for name, one in fields.items()})

    if kind == "Inventory":
        return make(inventory.Inventory, its | {"slots": [make(inventory.Slot, slot) for slot in its["slots"]]})
    if kind == "Shop":
        rows = {side: [None if row is None else make(shop.ShopItem, row) for row in its[side]] for side in ("stock", "own")}
        return make(shop.Shop, its | rows)
    if kind == "Descriptions":
        def equipment(told: Any) -> Any:
            stats = [make(descriptions.Stat, stat) for stat in told["stats"]]
            return make(descriptions.Equipment, told | {"stats": stats})

        return tuple(make(descriptions.Description, one | {"equipment": None if one["equipment"] is None else equipment(one["equipment"])}) for one in its)
    raise SystemExit(f"no step has a value of the kind {kind}")


def readings_from(told: Mapping[str, Any]) -> dict[str, Reading]:
    return {name: Reading.none(reason) if value is None else Reading.of(values_from(value)) for name, (value, reason) in told.items()}


def areas_from(told: Mapping[str, Any]) -> dict[str, ReadArea]:
    return {name: ReadArea(**it) for name, it in told.items()}


def slots_of(readings: Mapping[str, Reading]) -> Any:
    reading = readings.get("inventory")
    return None if reading is None or reading.value is None else [written(slot) for slot in reading.value.slots]


# The parts: after each step, what they say


def engine_learner(files: Folder, pictures: list[Any], steps: list[Any]) -> list[Any]:
    kept, seen_module._now = seen_module._now, lambda: NOW
    images, answers = [read_back(plain(one)) for one in pictures], []
    try:
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / "items"
            write_folder(folder, files)
            learner, before = Learner(SeenItems(folder)), contents(folder)
            for what, *given in steps:
                said: Any = None
                if what == "complete":
                    readings, new = learner.complete(images[given[0]], readings_from(given[1]), areas_from(given[2]))
                    said = [slots_of(readings), [list(one.values()) for one in new]]
                elif what == "gained":
                    events = [Event("item_gained", 1, 0.0, 1, {"item": item, "category": category}) for item, category in given[0]]
                    said = [list(one.values()) for one in learner.gained(events)]
                elif what == "picture":
                    said = learner.seen.picture(given[0], None if given[1] is None else images[given[1]], given[2], spilled=given[3])
                elif what == "save":
                    learner.seen.save()
                    now = contents(folder)
                    said, before = [changes(before, now), sorted(learner.seen.doubted)], now
                elif what == "unnamed":
                    said = [path.name for path in learner.seen.unnamed()]
                elif what == "waiting":
                    said = [list(one) for one in learner.seen.waiting()]
                else:  # add and named
                    said = getattr(learner.seen, what)(*given)
                answers.append(said)
    finally:
        seen_module._now = kept
    return answers


def engine_learned(pictures: list[Any], steps: list[Any]) -> list[Any]:
    images, answers = [read_back(plain(one)) for one in pictures], []
    with tempfile.TemporaryDirectory() as root:
        folder = Path(root) / "items"
        folder.mkdir()
        learned, writes = LearnedPictures(folder), 0
        for what, *given in steps:
            if what == "refresh":
                write_folder(folder, given[0])
                if given[0] and (folder / "seen.json").exists():  # two writes can fall into one tick of the disk's clock
                    import os

                    writes += 1
                    os.utime(folder / "seen.json", (1000 + writes, 1000 + writes))
                learned.refresh()
                answers.append([[[name, learned.named(name)] for name in learned.fingerprints], sorted(learned.doubted)])
            else:
                readings = learning.name_learned(images[given[0]], readings_from(given[1]), areas_from(given[2]), learned, given[3])
                answers.append(slots_of(readings))
    return answers


def engine_pointing(pictures: list[Any], steps: list[Any]) -> list[Any]:
    images, pointing = [read_back(plain(one)) for one in pictures], Pointing()
    return [slots_of(pointing.name(images[picture], readings_from(readings), areas_from(areas), again, letters)) for picture, readings, areas, again, letters in steps]


def engine_samples(pictures: list[Any], steps: list[Any]) -> list[Any]:
    """The names' samples and the values', each written before the next step."""
    class Clock:
        @staticmethod
        def now() -> Any:
            from datetime import datetime

            return datetime.fromisoformat(NOW)

    images, answers = [read_back(plain(one)) for one in pictures], []
    kept, samples_module.datetime = samples_module.datetime, Clock
    try:
        with tempfile.TemporaryDirectory() as root:
            folder, before = Path(root), {}
            names, values = Samples(folder), ValueSamples(folder)
            for picture, readings, areas, letters in steps:
                if picture is None:
                    names.no_picture()
                    answers.append(None)
                    continue
                given = images[picture], readings_from(readings), areas_from(areas), letters
                said = [bool(names.keep(*given)), bool(values.keep(*given))]
                names.wait()
                values.wait()
                now = contents(folder)
                answers.append([*said, {name: _without_time(it) if isinstance(it, str) else it for name, it in changes(before, now).items()}])
                before = now
    finally:
        samples_module.datetime = kept
    return answers


def _without_time(text: str) -> str:
    """The description of a sample without the line of its time, which is written in the zone of the computer."""
    return "\n".join(one for one in text.split("\n") if not one.startswith(' "time": '))


ASKED: dict[str, Callable[..., Any]] = {one.__name__: one for one in (engine_learner, engine_learned, engine_pointing, engine_samples)}


# What the Python tests do


def follow_all(recorder: Any, kept: list[Any]) -> None:
    from answers_engine import reading_of

    arguments: dict[int, dict[str, Any]] = {}
    numbers: dict[int, dict[str, int]] = {}
    folders: dict[int, tuple[Path, Folder]] = {}

    def begin(function: str, it: Any, **more: Any) -> None:
        recorder.begin(function, it, **more, pictures=[])
        arguments[id(it)], numbers[id(it)] = recorder.made[-1][2], {}

    def picture(it: Any, pixels: Any) -> int | None:
        if pixels is None:
            return None
        pixels = np.ascontiguousarray(pixels)
        key = hashlib.sha256(pixels.tobytes() + repr(pixels.shape).encode()).hexdigest()
        if key not in numbers[id(it)]:
            numbers[id(it)][key] = len(numbers[id(it)])
            arguments[id(it)]["pictures"].append(written(pixels))
        return numbers[id(it)][key]

    def readings_of(readings: Mapping[str, Reading]) -> dict[str, Any]:
        return {name: reading_of(reading) for name, reading in readings.items() if name in ("inventory", "shop", "descriptions")}

    def areas_of(areas: Mapping[str, ReadArea]) -> dict[str, Any]:
        return written(dict(areas))

    def known(it: Any) -> bool:
        return id(it) in arguments

    recorder.follow(kept, SeenItems, "__init__", lambda it, folder: begin("engine_learner", it, files=folder_of(Path(folder))))

    def learner(it: Learner, seen: SeenItems) -> None:
        if known(seen):
            recorder.steps[id(it)], arguments[id(it)], numbers[id(it)] = recorder.steps[id(seen)], arguments[id(seen)], numbers[id(seen)]

    recorder.follow(kept, Learner, "__init__", learner)
    recorder.follow(kept, Learner, "complete", lambda it, pixels, readings, areas: ["complete", picture(it, pixels), readings_of(readings), areas_of(areas)] if known(it) else None)
    recorder.follow(kept, Learner, "gained", lambda it, events: ["gained", [[e.data["item"], e.data["category"]] for e in events if e.kind == "item_gained"]] if known(it) else None)
    recorder.follow(kept, SeenItems, "add", lambda it, name, category, where: ["add", name, category, where])
    recorder.follow(kept, SeenItems, "named", lambda it, fingerprint: ["named", fingerprint])
    recorder.follow(kept, SeenItems, "picture", lambda it, fingerprint, art, name, spilled=False: ["picture", fingerprint, picture(it, art), name, spilled])
    for name in ("save", "waiting", "unnamed"):
        recorder.follow(kept, SeenItems, name, lambda it, name=name: [name])

    def learned(it: LearnedPictures, folder: Path) -> None:
        begin("engine_learned", it)
        folders[id(it)] = Path(folder), {}

    def refresh(it: LearnedPictures) -> Any:
        folder, before = folders[id(it)]
        now = folder_of(folder)
        folders[id(it)] = folder, now
        return ["refresh", changes(before, now)]

    recorder.follow(kept, LearnedPictures, "__init__", learned)
    recorder.follow(kept, LearnedPictures, "refresh", refresh)
    original = learning.name_learned

    def name_learned(pixels: Any, readings: Any, areas: Any, learned: Any, font_set: str = "crossover") -> Any:
        if not recorder.inside and known(learned):
            recorder.steps[id(learned)].append(["name", picture(learned, pixels), readings_of(readings), areas_of(areas), font_set])
        recorder.inside, before = True, recorder.inside
        try:
            return original(pixels, readings, areas, learned, font_set)
        finally:
            recorder.inside = before

    for module in (learning, loop):
        kept.append((module, "name_learned", original))
        module.name_learned = name_learned

    recorder.follow(kept, Pointing, "__init__", lambda it: begin("engine_pointing", it))
    recorder.follow(kept, Pointing, "name", lambda it, pixels, readings, areas, again=False, font_set="crossover":
                    [picture(it, pixels), readings_of(readings), areas_of(areas), again, font_set])

    # Both kinds of samples get the same pictures, so those of the names alone are written down.
    recorder.follow(kept, Samples, "__init__", lambda it, folder: begin("engine_samples", it))
    recorder.follow(kept, Samples, "no_picture", lambda it: [None, None, None, None])
    recorder.follow(kept, Samples, "keep", lambda it, pixels, readings, areas, font_set:
                    [picture(it, pixels), {name: reading_of(reading) for name, reading in readings.items() if name in ("inventory", "shop", "descriptions")}, areas_of(areas), font_set])


def usable(arguments: Mapping[str, Any]) -> bool:
    """Whether the steps hold only values that stand in a book: a test can hand over others on purpose."""
    try:
        json.dumps(arguments)
    except TypeError:
        return False
    return True
