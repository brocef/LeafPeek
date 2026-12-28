"""The made cases of the book of recordings (tools/answers_recordings.py). Every name in them is made up, and every picture is a few pixels."""

from __future__ import annotations

import json
import struct
import zlib
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import numpy as np

Case = dict[str, Any]
OLD = Path(__file__).resolve().parent.parent / "rust/books/old-recordings"
WIN = {"id": 7, "screen": [10.5, 20, 8, 6], "drawing": [8, 6]}
SIGNATURE = b"\x89PNG\r\n\x1a\n"
CAPTURE, PAGE = "saved with the overlay's Capture button", "saved with Capture on LeafPeek's web page"


# --- Pictures ---

def noise(seed: int, width: int = 8, height: int = 6, channels: int = 3) -> np.ndarray:
    """The same pixels on every computer and with every version of NumPy."""
    found, value = bytearray(), seed * 7919 + 1
    for _ in range(width * height * channels):
        value = (value * 1103515245 + 12345) % 2 ** 31
        found.append(value >> 16 & 255)
    return np.frombuffer(bytes(found), np.uint8).reshape(height, width, channels).copy()


def told(pixels: np.ndarray) -> Case:
    return {"width": pixels.shape[1], "height": pixels.shape[0], "bgr": pixels.tobytes().hex()}


def flat(value: int, width: int = 8, height: int = 16) -> np.ndarray:
    return np.full((height, width, 3), value, np.uint8)


def chunk(kind: bytes, data: bytes, wrong: int = 0) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) ^ wrong)


def header(width: int, height: int, depth: int = 8, colour: int = 2, interlaced: int = 0) -> bytes:
    return chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, interlaced))


def stored(data: bytes) -> bytes:
    """Packed without packing, so that the bytes are the same with every zlib."""
    blocks = [data[at:at + 65535] for at in range(0, len(data), 65535)] or [b""]
    return b"\x78\x01" + b"".join(struct.pack("<BHH", one is blocks[-1], len(one), len(one) ^ 0xFFFF) + one for one in blocks) + struct.pack(">I", zlib.adler32(data))


def rows(pixels: np.ndarray, filters: bytes = b"\0") -> bytes:
    """The pixels as a PNG has them, red first, each row after its filter. Only the filter 0 changes nothing: others give another picture."""
    order = [2, 1, 0, 3][:pixels.shape[2]] if pixels.shape[2] > 1 else [0]
    return b"".join(filters[at % len(filters):][:1] + row[:, order].tobytes() for at, row in enumerate(pixels))


KIND = {1: 0, 3: 2, 4: 6}


def png(pixels: np.ndarray, filters: bytes = b"\0") -> bytes:
    high, wide, channels = pixels.shape
    return SIGNATURE + header(wide, high, colour=KIND[channels]) + chunk(b"IDAT", stored(rows(pixels, filters))) + chunk(b"IEND", b"")


def fitting(width: int, height: int) -> Case:
    """A window whose picture has this size."""
    return WIN | {"screen": [10.5, 20, width, height], "drawing": [width, height]}


def hexed(data: bytes) -> Case:
    return {"hex": data.hex()}


def text(words: str) -> Case:
    return {"text": words}


# --- Recordings that are given ---

HEAD = {"type": "header", "format": 1, "created": "2026-12-01T20:15:30+09:00", "clock": "monotonic", "leafpeek": "0.3.0", "platform": "mac", "os": "macOS 26.1 (arm64)", "notes": "made up"}
AT = {"window": 7, "geometry": {"x": 10.5, "y": 20, "width": 8, "height": 6}, "drawing": {"width": 8, "height": 6}}


def shown(t: float, file: str, **more: Any) -> Case:
    return {"type": "frame", "t": t, **AT, "format": "png", "file": file, **more}


def lines(*entries: Any) -> Case:
    return text("".join((one if isinstance(one, str) else json.dumps(one, ensure_ascii=False)) + "\n" for one in entries))


def made(name: str, seconds: int = 4, notes: str = "made up", first: int = 1, **head: Any) -> dict[str, Case]:
    """A recording of a picture a second, with a failure and a note, as files."""
    entries = [HEAD | {"notes": notes} | head]
    files = {}
    for number in range(first, first + seconds):
        file = f"frames/{number:06}.png"
        files[f"{name}/{file}"] = hexed(png(noise(number)))
        entries.append(shown(float(number - first), file))
    entries += [{"type": "capture_failure", "t": seconds - 0.5, "reason": "timed_out", "detail": ""}, {"type": "note", "t": seconds - 0.25, "text": "the end"}]
    return {f"{name}/recording.jsonl": lines(*entries), **files}


def do(step: str, /, **given: Any) -> Case:
    return {"do": step, **given}


def folder(name: str, steps: list[Case], files: Mapping[str, Case] | None = None) -> Case:
    return {"case": f"folder: {name}", "do": "folder", "given": {"files": dict(files or {}), "steps": steps}}


# --- 1. Folders ---

def _written() -> Iterator[Case]:
    small = fitting(4, 3)
    yield folder("a recording is written and read", [
        do("open", path="recordings/evening", notes="an evening — made up \"quoted\"\\ and\ttabs", clock=100.0),
        do("window_found", window=WIN), do("frame", time=100.1, window=WIN, pixels=told(noise(1)), clock=100.2), do("frame", time=100.123456, window=WIN, pixels=told(noise(2)), took=0.0123456),
        do("frame", time=101, window=small, pixels=told(noise(3, 4, 3)), took=0), do("capture_failure", reason="timed_out", detail="the system said — nothing", time=101.5),
        do("capture_failure", reason="stream_lost", clock=101.75), do("note", text="a note\nof two lines"), do("window_lost", window=WIN, time=102.00005),
        do("entry", entry={"type": "step", "id": "stand", "settings": {"ui_size": "default", "filter": None}, "numbers": [1, 2.0, 1e-7, 1e16, -0.0, 123456789012345678901234567890]}),
        do("entry", entry={"t": 99, "type": "step_end", "id": "stand"}, time=102.25), do("close"), do("close"), do("entries", path="recordings/evening"),
        do("replay", path="recordings/evening", calls=["find", *["grab"] * 7])])
    yield folder("times: the start, before it, and rounding to four places", [
        do("open", path="a", start=10.0, clock=50.0), *[do("note", text=str(at), time=at) for at in (9.5, 10, 10.00004, 10.00005, 10.00006, 10.00015, 10.12345, 10.12355, 1e9, 10.0 + 1e-9)],
        do("note", text="now"), do("close"), do("open", path="b", start=0.1, clock=0.3), do("note", text="now"), do("frame", time=0.4, window=WIN, pixels=told(noise(1)), took=0.00005), do("close")])
    yield folder("the date in its zone", [step for at, now in enumerate(("2026-12-01T20:15:30.999999+09:00", "2027-01-01T00:00:00+00:00", "2026-06-30T23:59:59-03:30", "2026-06-30T23:59:59.5+05:45"))
                                          for step in (do("open", path=f"r{at}", now=now), do("close"))])
    yield folder("a recording that holds nothing", [do("open", path="deep/er/empty"), do("close"), do("entries", path="deep/er/empty"), do("replay", path="deep/er/empty", calls=["grab", "find"])])
    taken = {"there/recording.jsonl": lines(HEAD), "other/frames": {"folder": True}, "bare": {"folder": True}, "file": text("a file"), "stuff/a.txt": text("mine")}
    yield folder("a folder that is there already", [do("open", path=name) for name in ("there", "other", "bare", "stuff")], taken)
    yield folder("a folder that was made for it", [do("open", path=name, made=True) for name in ("gone", "file", "stuff", "other", "there", "bare")] + [do("close"), do("entries", path="bare")], taken)
    yield folder("pixels that do not fit the window", [do("open", path="a"), do("frame", time=0.0, window=WIN, pixels=told(noise(1, 6, 8))), do("frame", time=1.0, window=WIN, pixels=told(noise(1))), do("close")])
    yield folder("a file where the folder would be", [do("open", path="file"), do("open", path="file/below")], taken)
    yield folder("other letters in the names and the notes", [do("open", path="recordings/여름 메모", notes="여름 🍁 \u2028 \x7f"), do("frame", time=0.0, window=WIN, pixels=told(noise(1))),
                                                             do("close"), do("entries", path="recordings/여름 메모")])
    yield folder("twelve pictures and their names", [do("open", path="a")] + [do("frame", time=at / 8, window=fitting(2, 1), pixels=told(noise(at, 2, 1))) for at in range(12)] + [do("close")])
    yield folder("pictures of other sizes", [do("open", path="a")] + [do("frame", time=1.0, window=fitting(*size), pixels=told(noise(1, *size))) for size in ((1, 1), (17, 1), (1, 17), (33, 5))] + [do("close")])


def _read() -> Iterator[Case]:
    good = shown(0.0, "frames/000001.png")
    note = {"type": "note", "t": 1.0, "text": "x"}
    texts: dict[str, Case] = {
        "nothing at all": text(""), "only blank lines": text("\n\n  \n"), "no header": lines(good), "a header later": lines(note, HEAD), "a blank line first": lines("", HEAD, note),
        "blank lines between": lines(HEAD, "", "   ", note, ""), "lines that end as Windows ends them": text(lines(HEAD, note)["text"].replace("\n", "\r\n")),
        "an unfinished last line": text(lines(HEAD, note)["text"] + '{"type": "fra'), "a last line without an end that is whole": text(lines(HEAD, note)["text"] + json.dumps(good)),
        "an unfinished header alone": text('{"type": "head'), "a header without an end": text(json.dumps(HEAD)), "a broken line in the middle": lines(HEAD, '{"type": "fra', note),
        "a broken last line that has an end": lines(HEAD, note, '{"type": "fra'), "two broken lines": text(lines(HEAD, "{", "{")["text"] + "{"),
        "a header of format 2": lines(HEAD | {"format": 2}, note), "a header of format 1.0": lines(HEAD | {"format": 1.0}, note), "a header of format \"1\"": lines(HEAD | {"format": "1"}, note),
        "a header of format true": lines(HEAD | {"format": True}, note), "a header without a format": lines({"type": "header"}, note), "two headers": lines(HEAD, HEAD, note),
        "fields and types that nobody knows": lines(HEAD | {"more": [1, {"a": None}]}, {"type": "from_later", "t": 0.5, "x": 1}, good | {"extra": True}, note),
        "an entry without a type": lines(HEAD, {"t": 1}, note), "an entry without a time": lines(HEAD, {"type": "note", "text": "x"}),
        "a line that is a list": lines(HEAD, "[1, 2]", note), "a line that is a number": lines(HEAD, "5"), "a line that is null": lines(HEAD, "null"), "a header that is a list": lines("[]", note),
        "a header that is a number": lines("5", note), "numbers that JSON does not have": lines(HEAD, '{"type": "note", "t": NaN, "a": Infinity, "b": -Infinity}'),
        "number forms": lines(HEAD, '{"type": "note", "t": 1, "a": 1.0, "b": 1e3, "c": 1E-7, "d": -0, "e": -0.0, "f": 12345678901234567890123, "g": 0.1000}'),
        "a number that JSON does not have": lines(HEAD, '{"type": "note", "t": 01}', note), "a name twice": lines(HEAD, '{"type": "note", "t": 1, "t": 2}'),
        "a mark at the start (UTF-8 with BOM)": text("\ufeff" + lines(HEAD, note)["text"]), "not UTF-8": hexed(lines(HEAD)["text"].encode() + b'{"type": "note", "t": 1, "text": "\xe9"}\n'),
        "another end of a line inside a text": lines(HEAD, note | {"text": "a\u2028b\x85c\x0bd"}), "a single surrogate": lines(HEAD, '{"type": "note", "t": 1, "text": "\\ud83c"}'),
        "old Mac line ends": text(lines(HEAD, note)["text"].replace("\n", "\r")), "blanks around a line": lines("  " + json.dumps(HEAD) + "  ", "\t" + json.dumps(note)),
        "two entries on a line": lines(HEAD, json.dumps(note) + json.dumps(note), note), "a zero byte": hexed(lines(HEAD)["text"].encode() + b"\0\0\0\0")}
    for name, file in texts.items():
        yield folder(f"read: {name}", [do("entries", path="r"), do("replay", path="r", calls=["find", "grab"])], {"r/recording.jsonl": file})
    yield folder("read: no folder, an empty one and a file", [do(what, path=path, **more) for path in ("gone", "empty", "file") for what, more in (("entries", {}), ("replay", {"calls": ["grab"]}))],
                 {"empty": {"folder": True}, "file": text("x")})
    for name, about in {"a category and notes": '{"category": "building", "notes": "new notes"}', "names of its own": '{"format": 9, "type": "x", "more": 1}', "empty": "", "broken": '{"category": ',
                        "a list": "[1]", "null": "null", "a number": "3", "an empty object": "{}", "with a BOM": '\ufeff{"category": "a"}'}.items():
        files = {"recordings/r/recording.jsonl": lines(HEAD, note), "recordings/r/about.json": text(about)}
        yield folder(f"about.json: {name}", [do("entries", path="recordings/r"), do("listing"), do("describe", path="recordings/r", category="checking"), do("entries", path="recordings/r")], files)


def _replayed() -> Iterator[Case]:
    whole = png(noise(1))
    crops = {"type": "frame", "t": 0.5, **AT, "format": "png", "crops": [{"file": "frames/a.png", "x": 1, "y": 2}, {"file": "frames/b.png", "x": 5, "y": 0}]}
    files = {"r/frames/000001.png": hexed(whole), "r/frames/a.png": hexed(png(noise(2, 3, 2))), "r/frames/b.png": hexed(png(noise(3, 3, 6))), "r/frames/big.png": hexed(png(noise(4, 9, 7)))}

    def one(name: str, *entries: Any, calls: list[str] | None = None, more: Mapping[str, Case] | None = None) -> Case:
        return folder(f"replay: {name}", [do("replay", path="r", calls=calls or ["find", "grab", "grab", "grab"])], {"r/recording.jsonl": lines(HEAD, *entries), **files, **(more or {})})

    other = {"window": 8, "geometry": {"x": 0, "y": 0, "width": 4, "height": 3}, "drawing": {"width": 8, "height": 6}}
    yield one("a window that is found, lost and found again", {"type": "window_found", "t": 0.0, **AT}, shown(0.0, "frames/000001.png"), {"type": "window_lost", "t": 0.1, **AT},
              {"type": "window_found", "t": 0.2, **other}, {"type": "frame", "t": 0.3, **other, "format": "png", "file": "frames/000001.png"},
              calls=["find", "grab", "refresh", "grab", "refresh", "find", "grab", "refresh", "find"])
    yield one("no window anywhere", {"type": "capture_failure", "t": 0.0, "reason": "window_gone", "detail": "no window"}, calls=["find", "refresh", "grab", "find", "grab"])
    yield one("every reason", *[{"type": "capture_failure", "t": 0.1 * at, "reason": reason, "detail": reason[:3]} for at, reason in enumerate(
        ("window_gone", "minimized", "off_screen", "permission_missing", "timed_out", "failed", "stream_lost"))], calls=["grab"] * 8)
    yield one("a reason that nobody knows", {"type": "capture_failure", "t": 0.0, "reason": "from_later", "detail": ""}, shown(0.2, "frames/000001.png"))
    yield one("a failure without a detail", {"type": "capture_failure", "t": 0.0, "reason": "failed"}, shown(0.2, "frames/000001.png"))
    yield one("crops onto black", crops, calls=["grab"])
    yield one("a crop that reaches over the edge", crops | {"crops": [{"file": "frames/a.png", "x": 6, "y": 5}]}, calls=["grab"])
    yield one("a crop at a place below 0", crops | {"crops": [{"file": "frames/a.png", "x": -1, "y": 0}]}, calls=["grab"])
    yield one("no crops", crops | {"crops": []}, calls=["grab"])
    yield one("a picture that is missing", shown(0.0, "frames/000009.png"), shown(0.2, "frames/000001.png"))
    yield one("a picture that is cut off", shown(0.0, "frames/cut.png"), shown(0.2, "frames/000001.png"), more={"r/frames/cut.png": hexed(whole[:20])})
    yield one("an empty picture", shown(0.0, "frames/none.png"), shown(0.2, "frames/000001.png"), more={"r/frames/none.png": hexed(b"")})
    yield one("a picture of another size than its window", shown(0.0, "frames/big.png"), calls=["grab"])
    yield one("a frame without a file", {name: value for name, value in shown(0.0, "x").items() if name != "file"}, shown(0.2, "frames/000001.png"))
    yield one("a frame without a window", {"type": "frame", "t": 0.0, "format": "png", "file": "frames/000001.png"}, shown(0.2, "frames/000001.png"))
    yield one("steps and notes are passed over", {"type": "note", "t": 0.0, "text": "a"}, {"type": "step", "t": 0.0, "id": "s"}, shown(0.0, "frames/000001.png"), {"type": "step_end", "t": 0.1, "id": "s"},
              {"type": "from_later", "t": 0.1}, shown(0.2, "frames/000001.png", took=0.5))


def _cut() -> Iterator[Case]:
    base = made("recordings/all", 6)

    def cut(name: str, *cuts: tuple[float, float], files: Mapping[str, Case] | None = None, target: str = "recordings/part", source: str = "recordings/all") -> Case:
        steps = [step for at, (start, end) in enumerate(cuts) for path in [f"{target}{at or ''}"] for step in (
            do("cut", source=source, target=path, start=start, end=end, category="checking", notes=f"part {at}"), do("entries", path=path))]
        return folder(f"cut: {name}", [*steps, do("listing")], files or base)

    yield cut("both ends belong to it", (1.0, 3.0), (1.0, 1.0), (0, 99))
    yield cut("between pictures", (0.5, 2.5), (0.0001, 1.9999))
    yield cut("nothing in it", (0.1, 0.9), (50, 60), (3.0, 1.0))
    yield cut("only a failure in it", (5.4, 5.6))
    yield cut("times that round", (1 / 3, 4.1))
    yield cut("a target that is there", (1.0, 2.0), files=base | {"recordings/part/x.txt": text("mine")})
    yield cut("a source that is no recording", (1.0, 2.0), source="recordings/none")
    yield cut("something left over from a cut that never ended", (1.0, 2.0), files=base | {"recordings/.part.unfinished/frames/old.png": text("old")})
    yield cut("a picture that is missing", (0.0, 2.0), files={name: file for name, file in base.items() if not name.endswith("000002.png")})
    ragged = base | {"recordings/all/recording.jsonl": text(base["recordings/all/recording.jsonl"]["text"] + '{"type": "fra')}
    yield cut("a source whose last line is unfinished", (0.0, 2.0), files=ragged)
    yield cut("a source with a broken line", (0.0, 1.0), files=base | {"recordings/all/recording.jsonl": lines(HEAD, shown(0.0, "frames/000001.png"), "{", shown(1.0, "frames/000002.png"))})
    label = {"frame": "frames/000002.png", "display": {"ui_size": "default", "filter": None}, "values": {"level": 31}, "covered": [], "uncertain": [], "blurred": [], "drafted_by": "draft", "checked_by": "a person"}
    labelled = base | {"recordings/all/labels.jsonl": lines(label | {"frame": "frames/000001.png"}, label, label | {"frame": "frames/000006.png", "later": 1})}
    yield cut("labels go with their pictures", (1.0, 3.0), (2.0, 3.0), files=labelled)
    described = base | {"recordings/all/about.json": text('{"category": "building", "notes": "described"}')}
    yield cut("a source that was described", (1.0, 2.0), files=described)
    crops = {"type": "frame", "t": 1.0, **AT, "format": "png", "crops": [{"file": "frames/000001.png", "x": 0, "y": 0}, {"file": "frames/000002.png", "x": 0, "y": 0}]}
    yield cut("crops", (0.0, 2.0), files=base | {"recordings/all/recording.jsonl": lines(HEAD, crops)})
    yield folder("cut: the source is deleted, and the part keeps its pictures", [
        do("cut", source="recordings/all", target="recordings/part", start=1.0, end=2.0, category="checking", notes="kept"), do("listing"), do("delete", path="recordings/all"),
        do("replay", path="recordings/part", calls=["find", "grab", "grab", "grab"])], base)
    yield folder("cut: a part of a part", [do("cut", source="recordings/all", target="recordings/one", start=1.0, end=4.0, category="a", notes="1"),
                                            do("cut", source="recordings/one", target="recordings/two", start=1.0, end=2.0, category="b", notes="2"), do("entries", path="recordings/two")], base)


def _listed() -> Iterator[Case]:
    files = made("recordings/b", 2) | made("recordings/a", 1, notes="one") | made("recordings/z", 1, category="building") | made("recordings/.hidden", 1) | {
        "recordings/empty/recording.jsonl": lines(HEAD), "recordings/broken/recording.jsonl": lines(HEAD, shown(2.0, "frames/000001.png"), "{"), "recordings/none/x.txt": text("x"),
        "recordings/file": text("x"), "recordings/later/recording.jsonl": lines(HEAD | {"format": 2}), "recordings/nothing": {"folder": True},
        "recordings/z/labels.jsonl": lines({"a": 1})}
    yield folder("listing: many kinds", [do("listing")], files)
    for name, entries in {"an entry without a time": (HEAD, {"type": "note"}), "a header that is a list": ("[]",), "a last line that is a number": (HEAD, "5"),
                          "a category that is null": (HEAD | {"category": None},), "a category that is a number": (HEAD | {"category": 5},)}.items():
        yield folder(f"listing: a good recording beside one with {name}", [do("listing")], made("recordings/good", 1) | {"recordings/other/recording.jsonl": lines(*entries)})
    yield folder("listing: no folder of recordings", [do("listing")])
    yield folder("listing: pictures with two names count nowhere", [do("link", path="recordings/c/frames/000001.png", to="recordings/b/frames/000001.png"), do("listing")], made("recordings/b", 2))
    base = made("recordings/a", 1)
    yield folder("describe", [do("describe", path="recordings/a", category="building", notes="été 🍁"), do("describe", path="recordings/a", category="checking"), do("listing"),
                              do("describe", path="recordings/none", category="a", notes="b"), do("describe", path="recordings/a", category="", notes="")], base)
    yield folder("describe: a file that was left half written", [do("describe", path="recordings/a", category="c", notes="n")], base | {"recordings/a/about.json.new": text("{"), "recordings/a/about.new": text("{")})


LABEL = {"frame": "frames/000001.png", "display": {"ui_size": "default", "filter": None}, "values": {"level": 31, "exp_percent": 12.5, "character_name": "Hero A"}, "covered": ["job"], "uncertain": ["hp"],
         "blurred": ["character_name"], "drafted_by": "draft", "checked_by": None}


def _labelled() -> Iterator[Case]:
    base = made("r", 4)
    display = {"ui_size": "large", "filter": "smooth"}
    yield folder("labels: made, changed and checked", [
        do("labels", path="r"), do("prefill", path="r", frames=["frames/000003.png", "frames/000001.png"], display=display, drafted_by="draft"), do("save_label", path="r", label=LABEL),
        do("save_label", path="r", label=LABEL | {"checked_by": "somebody"}), do("mark_checked", path="r", frame="frames/000001.png", who="a person"),
        do("save_label", path="r", label=LABEL | {"values": {"level": 32}}), do("mark_checked", path="r", frame="frames/000009.png", who="a person"),
        do("prefill", path="r", frames=["frames/000001.png", "frames/000002.png"], display=display, drafted_by="again"), do("labels", path="r")], base)
    changed = LABEL | {"checked_by": "a person"}
    texts = {"a later line wins": lines(LABEL, LABEL | {"values": {"level": 1}}), "blank lines and Windows' ends": text("\r\n" + lines(LABEL)["text"].replace("\n", "\r\n") + "\r\n"), "nothing": text(""),
             "a broken last line": text(lines(LABEL)["text"] + '{"frame": "fr'), "a broken line in the middle": lines("{", LABEL), "a line without a frame": lines({"values": {}}, LABEL),
             "fields that nobody knows": lines(changed | {"more": {"x": [1, 2.50]}}), "a list": lines("[]"), "a whole last line without an end": text(json.dumps(changed)),
             "another end of a line inside a text": lines(LABEL | {"drafted_by": "a\u2028b"}), "a BOM": text("\ufeff" + lines(LABEL)["text"]), "missing fields": lines({"frame": "frames/000002.png"})}
    for name, file in texts.items():
        yield folder(f"labels: {name}", [do("labels", path="r"), do("save_label", path="r", label=LABEL | {"frame": "frames/000003.png"}), do("mark_checked", path="r", frame="frames/000001.png", who="a person")],
                     base | {"r/labels.jsonl": file})
    yield folder("labels: one that LeafPeek writes and cannot read again", [do("save_label", path="r", label=LABEL | {"drafted_by": "a\u2028b"}), do("labels", path="r")], base)
    yield folder("labels: a file left over from a writer that ended", [do("save_label", path="r", label=LABEL)], base | {"r/labels.jsonl.tmp": text("{"), "r/labels.tmp": text("{")})
    acts = [{"act": "save", "fields": {"level": {"value": " 1,031 "}, "exp": {"value": "12,345"}, "exp_percent": {"value": "12.50%"}, "job": {"covered": ""}, "hp": {"uncertain": "?"}, "mp": {"unset": "3"}}},
            {"act": "mark_checked"}, {"act": "go", "index": 1}, {"act": "mark_checked"}, {"act": "save", "fields": {"level": {"value": "x"}, "exp": {"value": ""}, "hp": {"guess": "1"}}},
            {"act": "save", "fields": {"character_name": {"value": "Hero B"}}, "display": display}, {"act": "go", "index": -5}, {"act": "next_unchecked"}, {"act": "next_unchecked"},
            {"act": "go", "index": 99}, {"act": "next_unchecked"}, {"act": "go", "index": 0}, {"act": "save", "fields": {}}]
    yield folder("the label form", [do("labelling", path="r", who="a person", acts=acts), do("labels", path="r")], base)
    yield folder("the label form: labels that are there", [do("labelling", path="r", who="a person", acts=[{"act": "save", "fields": {"level": {"value": "5"}}}, {"act": "next_unchecked"}])],
                 base | {"r/labels.jsonl": lines(changed, LABEL | {"frame": "frames/000003.png"}, LABEL | {"frame": "frames/000099.png"})})
    crops = {"type": "frame", "t": 1.0, **AT, "format": "png", "crops": [{"file": "frames/000002.png", "x": 0, "y": 0}, {"file": "frames/000001.png", "x": 0, "y": 0}]}
    yield folder("the label form: a frame of crops has its first crop's name", [do("labelling", path="c", who="a", acts=[{"act": "save", "fields": {"job": {"value": " Beginner "}}}])], {"c/recording.jsonl": lines(HEAD, crops)})
    yield folder("the label form: nothing to label", [do("labelling", path="e", who="a", acts=[]), do("labelling", path="gone", who="a", acts=[])], {"e/recording.jsonl": lines(HEAD)})


def _kept() -> Iterator[Case]:
    def capture(name: str, notes: str = CAPTURE, **head: Any) -> dict[str, Case]:
        return {path: file for path, file in made(f"recordings/{name}", 1, notes=notes, **head).items()}

    days = ["capture-20261201-201530", "capture-20261201-201530-2", "capture-20261201-201530-10", "capture-20261202-000000", "capture-20261130-235959"]
    five = {path: file for name in days for path, file in capture(name).items()}
    for kept in (0, 1, 3, 5, 9):
        yield folder(f"captures: {kept} are kept", [do("counted_captures", path="recordings"), do("captures", path="recordings", kept=kept), do("counted_captures", path="recordings")], five)
    yield folder("captures: the one just made stays", [do("captures", path="recordings", kept=1, just="capture-20261130-235959"), do("captures", path="recordings", kept=1, just="capture-19990101-000000")], five)
    odd = capture("capture-20261201-000001") | capture("capture-20261201-000002", notes="mine") | capture("capture-20261201-000003", category="building") | capture("capture-20261201-000004", notes=PAGE) | \
        capture("capture-20261201-000005-1") | capture("capture-20261201-000005-02") | capture("capture-20261301-000006") | capture("capture-20261201-250000") | capture("auto-item-20261201-000007") | \
        {"recordings/capture-20261201-000008": {"folder": True}, "recordings/capture-20261201-000009/recording.jsonl": lines(HEAD | {"notes": CAPTURE}, "{"), "recordings/capture-20261201-000010": text("a file")} | \
        capture("capture-20261201-000011") | {"recordings/capture-20261201-000011/about.json": text('{"category": "building", "notes": "kept"}')} | capture("capture-20261201-000012") | \
        {"recordings/capture-20261201-000012/labels.jsonl": lines(LABEL)} | capture("capture-20261201-000013") | {"recordings/capture-20261201-000013/mine.txt": text("mine")} | \
        {"recordings/capture-20261201-000014/recording.jsonl": lines(HEAD | {"notes": CAPTURE})} | \
        {"recordings/capture-20261201-000015/recording.jsonl": lines(HEAD | {"notes": CAPTURE}, shown(0.0, "frames/000001.png"), shown(1.0, "frames/000002.png")),
         "recordings/capture-20261201-000015/frames/000001.png": hexed(png(noise(1))), "recordings/capture-20261201-000015/frames/000002.png": hexed(png(noise(2)))}
    yield folder("captures: those that are the owner's, or are not captures", [do("counted_captures", path="recordings"), do("captures", path="recordings", kept=0), do("captures", path="recordings", kept=0)], odd)
    many = {path: file for at in range(14) for path, file in {f"recordings/capture-20261201-0000{at:02}/recording.jsonl": lines(HEAD | {"notes": CAPTURE}, shown(0.0, "frames/000001.png")),
                                                             f"recordings/capture-20261201-0000{at:02}/frames/000001.png": hexed(png(noise(at, 1, 1)))}.items()}
    yield folder("captures: only so many at once", [do("captures", path="recordings", kept=1)] * 3, many)
    yield folder("captures: no folder", [do("counted_captures", path="recordings"), do("captures", path="recordings", kept=1), do("leftovers", path="recordings"), do("at_start", captures_kept=1, pictures_kept=1)])
    half = capture(".capture-20261201-000001.deleting") | capture(".capture-20261201-000002.deleting", notes="mine") | capture(".mine.deleting") | capture("capture-20261201-000003") | \
        {"recordings/.capture-20261201-000004.deleting": {"folder": True}, "recordings/.capture-20261201-000005.deleting": text("a file"), "recordings/.part.unfinished/x.txt": text("x")}
    yield folder("leftovers of deletions that did not end", [do("leftovers", path="recordings"), do("leftovers", path="recordings")], half)
    pictures = {f"debug/{stem}{end}": text("{}") if end == ".json" else hexed(png(noise(1, 1, 1))) for stem in (
        "20261201-000001-000001-item", "20261201-000001-000002-item", "20261201-000002-level", "20261201-000003-000001-hp", "20261130-000009-000001-exp") for end in (".png", ".json")}
    for kept in (0, 2, 5):
        yield folder(f"debug pictures: {kept} are kept", [do("counted_pictures", path="debug"), do("debug_pictures", path="debug", kept=kept), do("counted_pictures", path="debug")], pictures)
    strange = pictures | {"debug/20261201-000004-000001-item.png": hexed(b"x"), "debug/20261201-000005-000001-item.json": text("{}"), "debug/mine.png": hexed(b"x"), "debug/20261201-000006-000001-item.txt": text("x"),
                          "debug/20261201-000007-000001-item.png/x": text("a folder"), "debug/20261399-000008-000001-item.png": hexed(b"x"), "debug/20261201-000009-000001-item.PNG": hexed(b"x")}
    yield folder("debug pictures: halves and strangers", [do("counted_pictures", path="debug"), do("debug_pictures", path="debug", kept=1, just="20261130-000009-000001-exp"), do("debug_pictures", path="debug", kept=0)], strange)
    yield folder("at the start all three", [do("at_start", captures_kept=2, pictures_kept=1)], five | pictures | half)


def _single() -> Iterator[Case]:
    files = {"a.png": hexed(png(noise(1))), "grey.png": hexed(png(noise(2, channels=1))), "alpha.png": hexed(png(noise(3, channels=4))), "empty.png": hexed(b""), "words.png": text("not a picture"),
             "cut.png": hexed(png(noise(1))[:60]), "bom.txt": text("x"), "folder.png": {"folder": True}, "filters.png": hexed(png(noise(4), bytes(range(5)))), "picture.jpg": hexed(png(noise(5)))}
    yield folder("pictures that are read", [do("picture", path=name) for name in (*files, "gone.png")], files)
    yield folder("pictures that are written", [do("write_picture", path=path, pixels=told(noise(6))) for path in ("a.png", "a.png", "여름.png", "none/a.png", "a", "a.nothing")]
                 + [do("picture", path="여름.png")])
    failed = {"item": "no text — né", "hp": ["a", 1]}
    yield folder("debug pictures that are written", [
        do("debug_picture", pixels=told(noise(1)), failed=failed, now="2026-12-01T20:15:30.000250+09:00"), do("debug_picture", pixels=told(noise(1)), failed=failed, now="2026-12-01T20:15:30.000250+09:00"),
        do("debug_picture", pixels=told(noise(2)), failed={"level": ""}, area=[2, 1, 4, 3], now="2026-12-01T20:15:31+09:00"),
        do("debug_picture", pixels=told(noise(2)), failed={"level": ""}, area=[6, 4, 40, 30], now="2026-12-01T20:15:32+09:00")])
    yield folder("where a recording is meant to be", [do("recording_path", name=name) for name in ("evening", "a b", "여름", "one/two", "./here", "{folder}/x/y", "..", ".")])
    yield folder("the chosen data folder", [do("chosen_data_folder", value=value) for value in (None, "", "{folder}/mine", "~/other", "~", "relative", "./x", 5, True, ["a"], 1.5, " ", "{folder}/file/below")]
                 + [do("chosen_data_folder", value="{folder}/unmade", make=False), do("chosen_data_folder", value="unmade", make=False)], {"file": text("x")})
    for name, settings in {"no settings": None, "a folder of its own": "data_folder: '~/mine'\n", "a folder that cannot be": "data_folder: mine\n", "settings that are broken": "data_folder: [\n",
                           "settings that are a list": "- 1\n", "nothing in it": ""}.items():
        given = {} if settings is None else {"settings/core.yaml": text(settings)}
        yield folder(f"the data folder: {name}", [do("data_folder"), do("data_folder", make=False)], given)
    yield folder("the data folder: without LEAFPEEK_DATA, and with ~ in it", [do("data_folder", environment=one) for one in (None, "", "~/there")])


def _old() -> Iterator[Case]:
    for path in sorted(OLD.glob("*.json")):
        files = json.loads(path.read_text(encoding="utf-8"))
        yield folder(f"what LeafPeek {path.stem} wrote", [
            do("listing"), do("entries", path="recordings/made-up-evening"), do("replay", path="recordings/made-up-evening", calls=["find", *["grab"] * 7]), do("labels", path="recordings/made-up-evening"),
            do("entries", path="recordings/made-up-part"), do("replay", path="recordings/made-up-part", calls=["find", *["grab"] * 4]), do("labels", path="recordings/made-up-part"),
            do("counted_captures", path="recordings"), do("counted_pictures", path="debug"), do("cut", source="recordings/made-up-evening", target="recordings/new", start=0.5, end=2.5, category="new", notes=""),
            do("at_start", captures_kept=0, pictures_kept=0)], files)


# --- 2. Clips ---

def _clips() -> Iterator[Case]:
    def seen(at: float, seed: int | None = None, **more: Any) -> Case:
        return do("next", time=at, window=fitting(4, 3), pixels=told(noise(int(at) if seed is None else seed, 4, 3)), **more)

    def blind(at: float, reason: str = "minimized") -> Case:
        return do("next", time=at, window=None, reason=reason)

    def one(name: str, *steps: Case, in_play: list[float] | None = None, kept: int = 1000, before: float = 3, after: float = 2, files: Mapping[str, Case] | None = None) -> Case:
        return {"case": f"clips: {name}", "do": "clips", "given": {"before": before, "after": after, "kept": kept, "in_play": in_play, "files": dict(files or {}), "steps": list(steps)}}

    def run(start: int, end: int) -> list[Case]:
        return [seen(float(at)) for at in range(start, end)]

    save = do("save", what="item")
    yield one("the seconds before and after", *run(1, 7), save, *run(7, 11))
    yield one("both edges belong to it", *run(1, 5), save, seen(5.0), seen(5.9999, 5), seen(6.0), seen(6.5, 7))
    yield one("a second moment makes it longer and keeps its name", *run(1, 5), save, seen(5.0), do("save", what="other"), *run(6, 9))
    yield one("a later moment makes a recording of its own", *run(1, 3), save, *run(3, 6), do("save", what="other", now="2026-12-01T20:15:41+09:00"), *run(6, 9))
    yield one("nothing to save before the first picture", save, do("capture", clock=5.0), do("capture_to", path="a", notes="n"), do("record_to", path="a", notes="n", longest=5.0), do("stop_recording"))
    yield one("times without a picture", seen(1.0), blind(2.0), blind(3.0, "off_screen"), save, blind(4.0, "failed"), seen(5.0), seen(6.0))
    yield one("only times without a picture", blind(1.0), save, blind(2.0), blind(3.5))
    yield one("the input ends", *run(1, 3), save, do("end"), do("end"))
    yield one("LeafPeek is closed", *run(1, 3), save, seen(3.0), do("close"))
    yield one("until it is closed", *run(1, 3), do("save", what="all", until_closed=True), *run(3, 9), save, do("record_to", path="a", notes="n", longest=5.0), do("stop_recording"), do("close"))
    yield one("until it is closed, asked for while a moment is written", *run(1, 3), save, do("save", what="all", until_closed=True), *run(3, 8), do("close"), in_play=[1.0, 4.0])
    yield one("only pictures of play", *run(1, 5), save, *run(5, 9), in_play=[2.0, 4.0, 5.0, 7.0])
    yield one("no picture of play at all", *run(1, 4), save, *run(4, 8), in_play=[])
    yield one("play that ends, with times without a picture", seen(1.0), blind(2.0), seen(3.0), save, blind(4.0), seen(5.0), seen(6.0), in_play=[1.0])
    yield one("the clock of the pictures goes back", *run(5, 8), save, seen(1.0), seen(2.0), seen(9.0), seen(10.0))
    yield one("the disk is full", *run(1, 3), save, do("full"), *run(3, 5), do("room"), *run(5, 7), save, *run(7, 11))
    yield one("the disk is full from the start", *run(1, 3), do("full"), do("save", what="item"), seen(3.0), do("capture"), do("capture_to", path="recordings/t", notes="n"), do("record_to", path="recordings/u", notes="n", longest=1.0), seen(4.0))
    yield one("a folder with the moment's name", *run(1, 3), save, seen(3.0), files={"recordings/auto-item-20261201-201530/x.txt": text("mine")})
    capture = do("capture", clock=12.5)
    yield one("captures in the same second", *run(1, 3), capture, capture, do("capture", note=PAGE), do("capture", now="2026-12-01T20:15:31.9+09:00"))
    yield one("a capture is the newest picture there is", *run(1, 3), blind(3.0), capture)
    yield one("no picture is young enough for a capture", seen(1.0), blind(5.0), blind(9.0), capture)
    yield one("a capture beyond the limit", seen(1.0), capture, do("capture", now="2026-12-01T20:15:31+09:00"), do("capture", now="2026-12-01T20:15:32+09:00"), kept=2)
    yield one("a limit of one, and the clock was put back", seen(1.0), capture, do("capture", now="2026-11-01T01:30:00+09:00"), kept=1)
    yield one("a capture while the disk is full", seen(1.0), do("full"), capture, do("room"), capture)
    yield one("a capture shows what is not play too", *run(1, 3), capture, in_play=[])
    yield one("a file where the recordings would be", *run(1, 3), capture, save, seen(3.0), files={"recordings": text("a file")})
    task = do("record_to", path="recordings/task", notes="a task", longest=3.0)
    yield one("a task's capture", *run(1, 3), do("capture_to", path="recordings/t", notes="a task"), do("capture_to", path="recordings/t", notes="again"))
    yield one("a task's recording and its longest time", *run(1, 4), task, task, save, capture, *run(4, 9))
    yield one("a task's recording is stopped", *run(1, 4), task, seen(4.0), do("stop_recording"), seen(5.0), do("stop_recording"), seen(6.0))
    yield one("a task's recording is closed", *run(1, 4), task, seen(4.0), do("close"))
    yield one("a task's recording holds what is not play", *run(1, 4), task, *run(4, 8), in_play=[1.0])
    yield one("a task's recording while a moment is written", *run(1, 3), save, task, *run(3, 6), task, seen(6.0), seen(9.0))
    yield one("a task's recording and a full disk", *run(1, 3), task, do("full"), seen(3.0), do("room"), seen(4.0), do("record_to", path="recordings/task", notes="", longest=1.0), do("record_to", path="recordings/task2", notes="", longest=1.0), seen(6.0))


# --- 3 to 6 ---

def _distinct() -> Iterator[Case]:
    def one(name: str, pictures: list[np.ndarray], threshold: float = 4.0) -> Case:
        return {"case": f"distinct: {name}", "do": "distinct", "given": {"threshold": threshold, "pictures": [told(picture) for picture in pictures]}}

    def strip(value: int, above: int = 0, height: int = 16) -> np.ndarray:
        found = flat(above, height=height)
        found[height - height // 8:] = value
        return found

    yield one("the difference is to the last one that was kept", [flat(value) for value in (100, 102, 104, 105, 106, 109, 110, 100, 104, 96, 95)])
    yield one("a difference of just the threshold is none", [flat(value) for value in (0, 4, 5, 9, 10)])
    yield one("only the lowest eighth counts", [strip(10), strip(10, 200), strip(15, 200), strip(15)])
    yield one("where the lowest eighth begins", [strip(10, height=high) for high in (16, 17, 23, 24)] + [strip(20, 200, high) for high in (7, 7, 8, 9)])
    yield one("other sizes are other pictures", [flat(1), flat(1, 9), flat(1, 9, 24), flat(1, 9, 24), flat(1)])
    half = flat(100)
    half[-1, :, 0] = 124
    more = half.copy()
    more[-1, 0, 1] = 101
    yield one("the mean over pixels and colours", [flat(100), half, more])
    for threshold in (0, 0.5, 300):
        yield one(f"a threshold of {threshold}", [flat(value) for value in (7, 7, 8, 9, 255, 0)], threshold)


def _names() -> Iterator[Case]:
    yield {"case": "names", "do": "names", "given": {"names": [
        "capture-20261201-201530", "capture-20261201-201530-1", "capture-20261201-201530-2", "capture-20261201-201530-02", "capture-20261201-201530-10", "capture-20261201-201530-", "capture-20261201-201530-x",
        "capture-20260229-201530", "capture-20240229-235959", "capture-20261201-240000", "capture-20261201-235960", "capture-00000101-000000", "capture-00010101-000000", "Capture-20261201-201530", "capture-2026121-201530",
        "capture-20261201-201530\n", " capture-20261201-201530", "capture-٢٠٢٦١٢٠١-201530", "auto-item-20261201-201530", ".capture-20261201-201530.deleting", "20261201-201530-000250-item", "20261201-201530-item",
        "20261201-201530-000250-", "20261201-201530-000250", "20261201-201530-", "20261201-201530-1234567-item", "20261201-201530-000250-item-of-more", "20261301-201530-000250-item", "20261201-201530-000250-a\nb", ""]}}


def _form() -> Iterator[Case]:
    fields = [["level", one] for one in ("31", " 31 ", "1,031", "-5", "+5", "3 1", "3.0", "1_000", "1__0", "٣", "0031", "", "  ", ",", "x", "1e3", "99999999999999999999999")] + \
        [["exp_percent", one] for one in ("12.5", "12.50%", "12%%", "% 12", "12 %", "1,5", ".5", "5.", "1e2", "nan", "inf", "-0", "1_0.5", "", "%", "0x10", "٣.٥")] + \
        [["character_name", one] for one in (" Hero A ", "", "\t", "12")] + [["exp_format", "percent"], ["job", "여름"], ["unknown", " 5 "]]
    yield {"case": "form", "do": "form", "given": {"fields": fields}}


def _message(head: Mapping[str, Any] | bytes, rest: bytes = b"") -> str:
    data = head if isinstance(head, bytes) else json.dumps(head).encode()
    return (struct.pack(">I", len(data)) + data + rest).hex()


def _parts() -> Iterator[Case]:
    def one(name: str, steps: list[Case]) -> Case:
        return {"case": f"parts: {name}", "do": "parts", "given": {"steps": steps}}

    full = {"do": "full", "pixels": told(noise(1))}
    first = {"picture": 2, "on": None, "start": [0, 0], "exact": False, "places": None, "strip": 0}

    def take(head: Mapping[str, Any] | bytes, picture: bytes = b"", places: Any = None, scale: int | None = 2) -> Case:
        return {"do": "take", "message": _message(head, picture), "places": places, "scale": scale}

    held = noise(2, 4, 3)
    begin = [full, take(first, png(held))]
    after, on = noise(3, 4, 3), zlib.crc32(held.tobytes())
    then = first | {"picture": 3, "on": on}
    new = held + after
    yield one("a first whole, a difference and one more", [*begin, take(then, png(after)), take(then | {"picture": 4, "on": zlib.crc32(new.tobytes())}, png(after, bytes(range(5)))), take(then, png(after)), take(first, png(held))])
    places = {"inventory": [1, 1, 2, 1], "shop": [2, 0, 2, 2]}
    yield one("places, which may overlap; what is outside them is not looked at", [*begin, take(then | {"places": 5}, png(after), places), take(then | {"places": 5}, png(after), places)])
    yield one("places with nothing in them", [*begin, take(then | {"places": 1}, png(after), {})])
    yield one("a checksum that is wrong, and nothing is held then", [*begin, take(then | {"on": on ^ 1}, png(after)), take(then, png(after))])
    yield one("without a full picture, or a size of the interface", [take(first, png(held)), full, take(first, png(held), scale=None), take(first, png(held))])
    yield one("a start that does not fit the interface's size", [full, take(first, png(held), scale=1), take(first | {"start": None}, png(noise(2)), scale=2), take(first | {"start": None}, png(noise(2)), scale=1)])
    yield one("a difference at normal size builds on the full picture", [full, take(first | {"on": zlib.crc32(noise(1).tobytes()), "start": None}, png(noise(4)), scale=1), {"do": "empty"},
                                                                          take(first | {"on": 5, "start": None}, png(noise(4)), scale=1)])
    yield one("another start or exact than before", [*begin, take(then | {"exact": True}, png(after)), *begin, take(then | {"start": [0, 1]}, png(after))])
    yield one("places that nobody knows", [*begin, take(then | {"places": 1}, png(after)), *begin, take(then, png(after), places)])
    for down in (0, 1):
        for across in (0, 1):
            for wide, high in ((8, 6), (9, 7)):
                half = noise(5, (wide - across) // 2, (high - down) // 2)
                yield one(f"doubled from {down}, {across} in {wide} x {high}", [{"do": "full", "pixels": told(noise(1, wide, high))}, take(first | {"start": [down, across]}, png(half))])
    yield one("exact", [full, take(first | {"exact": True}, png(held)), take(then | {"exact": True}, png(after))])
    yield one("four channels lose the last", [full, take(first, png(np.dstack([held, np.full((3, 4), 255, np.uint8)]))), take(first, png(noise(6, 4, 3, 4)))])
    strip = png(noise(7, 2, 1))
    yield one("a strip at the end", [full, take(first | {"strip": len(strip)}, png(held) + strip), take(first | {"strip": len(strip) + 1}, png(held) + strip)])
    yield one("a picture too small to halve", [{"do": "full", "pixels": told(noise(1, 1, 1))}, take(first, png(held))])
    yield one("damaged on the way", [*begin, take(then, png(after)[:-1]), take(then, png(after))])

    good = {**first, "on": None}
    yield one("heads that are right", [{"do": "numbered", "message": _message({"picture": number}, rest)} for number, rest in ((0, b""), (2 ** 53 - 1, b"rest"))]
              + [{"do": "numbered", "message": _message(b' {"picture" : 7}'.ljust(1000), b"x")}])
    wrong: list[Any] = [_message(data) for data in (b"{on: 1}", b"\xff\xfe\xfd\x80", b'{"picture": NaN}', b"[" * 1000, b'{"a":' * 200, b"9" * 990, b"[]", b"5", b"null", b"{}", b'{"picture": 1, "more": 2}', b'{"picture": 1, "picture": 2}',
                                                   b'\xef\xbb\xbf{"picture": 1}', b'{"picture": 1.0}', b'{"picture": 1e0}', b'{"picture": -0}', b'{"picture": true}', b'{"picture": -1}', b'{"picture": 9007199254740992}',
                                                   b'{"picture": null}', b'{"picture": "5"}', b'{"picture": 1}'.ljust(1001), '{"picture": 1}'.encode("utf-16"), '{"picture": 1}'.encode("utf-16-le"), b'{"picture": 1}\0')]
    yield one("heads of a full picture, right and wrong", [{"do": "numbered", "message": one_} for one_ in ("", "000000", "0000000000", "000000507b7d", "ffffffff7b7d", *wrong)])
    heads = [{name: value for name, value in good.items() if name != key} for key in good] + [good | {"more": 1}]
    for key, values in {"on": (True, 5.0, -1, 2 ** 32, "5", [5]), "places": (True, 5.0, -1, 0, "5", 1), "strip": (True, 5.0, -1, None, "5", 1, 4), "exact": (0, 1, None, "true"),
                        "start": ([2, 0], [0, -1], [True, 0], [0.0, 0], [0], [0, 0, 0], [], 0, "00", {"0": 0}, [[0], 0], [None, None])}.items():
        heads += [good | {key: value} for value in values]
    heads += [good | {"on": 5, "places": 1, "strip": 4}, good | {"on": 5, "start": None, "strip": 4}, good | {"start": [1, 0], "exact": True}, good | {"start": None, "exact": True}]
    yield one("heads of a difference that are wrong", [take(head, b"1234") for head in heads])

    small = noise(8, 4, 3)
    raw = rows(small)
    end = chunk(b"IEND", b"")

    def drawn(stream: bytes | None = None, start: bytes | None = None, extra: bytes = b"", past: bytes = b"", pieces: int = 1, bad: int = 0) -> bytes:
        stream = stored(raw) if stream is None else stream
        step = max(1, -(-len(stream) // pieces))
        return SIGNATURE + (header(4, 3) if start is None else start) + extra + b"".join(chunk(b"IDAT", stream[at:at + step], bad) for at in range(0, len(stream), step)) + end + past

    def filtered(row: int, byte: int) -> bytes:
        return raw[:row * 13] + bytes([byte]) + raw[row * 13 + 1:]

    longest = len(raw) - 3 + 64 * 1024
    pictures = {
        "right": drawn(), "in pieces": drawn(pieces=9), "with a text": drawn(extra=chunk(b"tEXt", b"a\0b")), "with the longest text": drawn(extra=chunk(b"tEXt", b"a" * (longest - len(drawn()) - 12))),
        "a byte longer": drawn(extra=chunk(b"tEXt", b"a" * (longest - len(drawn()) - 11))), "a wrong checksum of a text": drawn(extra=chunk(b"tEXt", b"a", 1)), "nothing": b"", "GIF": b"GIF89a" + drawn()[6:],
        "the signature alone": SIGNATURE, "another width": drawn(start=header(5, 3)), "another height": drawn(start=header(4, 2)), "a huge size": drawn(start=header(2 ** 31 - 1, 2 ** 31 - 1)),
        "16 bits": drawn(start=header(4, 3, depth=16)), "4 bits": drawn(start=header(4, 3, depth=4)), "a palette": drawn(start=header(4, 3, colour=3)), "grey": drawn(start=header(4, 3, colour=0)),
        "interlaced": drawn(start=header(4, 3, interlaced=1)), "no header": SIGNATURE + chunk(b"IDAT", stored(raw)) + end, "a short header": drawn(start=chunk(b"IHDR", b"\0" * 12)),
        "bytes after its end": drawn(past=b"\0"), "a chunk after its end": drawn(past=chunk(b"tEXt", b"")), "no end": drawn()[:-12], "a cut end": drawn()[:-1], "an end with content": drawn()[:-12] + chunk(b"IEND", b"x"),
        "a chunk of 4 GB": drawn()[:-12] + b"\xff\xff\xff\xffIDAT\0\0\0\0", "no pixel data": SIGNATURE + header(4, 3) + end, "a byte short": drawn(stored(raw[:-1])), "a byte long": drawn(stored(raw + b"\0")),
        "empty data": drawn(stored(b"")), "a stream without an end": drawn(stored(raw)[:-4]), "a stream cut in the middle": drawn(stored(raw)[:20]), "bytes after the stream": drawn(stored(raw) + b"x"),
        "a second stream": drawn(stored(raw) * 2), "a wrong checksum of the stream": drawn(stored(raw)[:-1] + bytes([stored(raw)[-1] ^ 1])), "not a stream": drawn(b"no" * 20),
        "bytes after the stream in a chunk of their own": drawn()[:-12] + chunk(b"IDAT", b"x") + end, "an empty chunk after the stream": drawn()[:-12] + chunk(b"IDAT", b"") + end,
        "a wrong checksum of the header": drawn(start=header(4, 3)[:-1] + bytes([header(4, 3)[-1] ^ 1])), "a wrong checksum of the pixel data": drawn(bad=1), "a wrong checksum of the end": drawn()[:-1] + b"x",
        "every filter": drawn(stored(rows(small, b"\x01\x02\x03"))), "two more filters": drawn(stored(rows(small, b"\x04\x03\x04"))), "the filter 5": drawn(stored(filtered(0, 5))), "the filter 255": drawn(stored(filtered(2, 255)), pieces=7)}
    for name, data in pictures.items():
        yield one(f"a PNG: {name}", [{"do": "decode", "png": data.hex(), "width": 4, "height": 3}])
    yield one("a PNG: sizes of nothing", [{"do": "decode", "png": drawn(start=header(0, 3)).hex(), "width": 0, "height": 3}, {"do": "decode", "png": drawn(start=header(1_000_001, 1)).hex(), "width": 1_000_001, "height": 1}])


def cases() -> Iterator[Case]:
    for some in (_written, _read, _replayed, _cut, _listed, _labelled, _kept, _single, _old, _clips, _distinct, _names, _form, _parts):
        yield from some()
