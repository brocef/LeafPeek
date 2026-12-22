"""Keeping at most a set number of Capture-button pictures and debug pictures, deleting the oldest (design 8.4 and 14.2).

Every change this module makes on disk goes through `_change`, which checks its own input, so that the tests can guard it
and so that nothing but a capture, its dot name, or a debug picture can ever be renamed or deleted here."""

from __future__ import annotations

import functools
import logging
import os
import re
import shutil
import stat
import threading
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from leafpeek.frames import recording

log = logging.getLogger("leafpeek")
BOUND = 10  # at most this many captures, or debug pictures, are deleted in one application of a limit
# The notes of the captures a player asks for: with the overlay's Capture button, and with Capture on the web page. Only captures with
# exactly one of these notes are counted, so changing a text stops the captures saved before the change from being counted: they would
# then be kept for ever.
CAPTURE_NOTE = "saved with the overlay's Capture button"
PAGE_CAPTURE_NOTE = "saved with Capture on LeafPeek's web page"
CAPTURE_NOTES = frozenset({CAPTURE_NOTE, PAGE_CAPTURE_NOTE})
_COUNTED = re.compile(r"capture-([0-9]{8})-([0-9]{6})(?:-([2-9]|[1-9][0-9]+))?")  # rule 2: a capture's own name, numbered from 2
_FRAME = "frames/000001.png"
_captures_lock, _pictures_lock = threading.Lock(), threading.Lock()  # one thread at a time applies each limit, in one process

# Patterns are written with [0-9], never \d, which in Python also matches the digits of other scripts.
_CAPTURE = re.compile(r"capture-[0-9]{8}-[0-9]{6}(?:-[0-9]+)?")
_DOT = re.compile(r"\.(capture-[0-9]{8}-[0-9]{6}(?:-[0-9]+)?)\.deleting")
_PICTURE_NOW = re.compile(r"([0-9]{8})-([0-9]{6})-([0-9]{6})-(.+)")  # what debug.py writes since microseconds were added
_PICTURE_OLD = re.compile(r"([0-9]{8})-([0-9]{6})-(.+)")  # older ones, without microseconds
_ENDINGS = (".png", ".json")


def _when(day: str, time: str) -> datetime | None:
    try:
        return datetime.strptime(day + time, "%Y%m%d%H%M%S")
    except ValueError:
        return None


def picture_key(stem: str) -> tuple[datetime, int, str] | None:
    """The order of a debug picture by the time in its name (`stem`, without .png or .json), or None when the name is not one."""
    if found := _PICTURE_NOW.fullmatch(stem):
        when = _when(found[1], found[2])
        return None if when is None else (when, int(found[3]), found[4])
    if (found := _PICTURE_OLD.fullmatch(stem)) and not re.match(r"[0-9]{6}-", found[3]):
        when = _when(found[1], found[2])
        return None if when is None else (when, 0, found[3])
    return None


def _picture_file(name: str) -> bool:
    return any(name.endswith(e) and picture_key(name[:-len(e)]) is not None for e in _ENDINGS)


def _check(action: str, folder: Path, name: str, new_name: str | None) -> None:
    """Raises ValueError (not an OSError, so that no handler of files that cannot be deleted swallows it) unless the change is one of
    the three this module exists for."""
    for given in (name, new_name):
        if given is not None and ("/" in given or "\\" in given or given in ("", ".", "..")):
            raise ValueError(f"{action}: {given!r} is not a bare name")
    if os.path.islink(folder):
        raise ValueError(f"{action}: the folder {folder} is a symbolic link")
    if action == "delete folder":
        if folder.name != "recordings" or not _DOT.fullmatch(name) or new_name is not None:
            raise ValueError(f"{action}: {name!r} in {folder} is not a capture being deleted")
        wanted = stat.S_ISDIR
    elif action == "rename":
        if folder.name != "recordings" or new_name is None:
            raise ValueError(f"{action}: {name!r} in {folder} is not a capture")
        names = {name, new_name}
        plain = next((n for n in names if _CAPTURE.fullmatch(n)), None)
        if plain is None or names != {plain, f".{plain}.deleting"}:
            raise ValueError(f"{action}: {name!r} to {new_name!r} is not a capture to its dot name or back")
        wanted = stat.S_ISDIR
    elif action == "delete file":
        if folder.name != "debug" or not _picture_file(name) or new_name is not None:
            raise ValueError(f"{action}: {name!r} in {folder} is not a debug picture")
        wanted = stat.S_ISREG
    else:
        raise ValueError(f"{action!r} is not a change this module makes")
    if not wanted(os.lstat(folder / name).st_mode):  # lstat: a symbolic link is never followed, and is refused here
        raise ValueError(f"{action}: {name!r} in {folder} is not a {'regular file' if wanted is stat.S_ISREG else 'folder'}")


def _change(action: str, folder: Path, name: str, new_name: str | None = None) -> None:
    """The one function that changes anything on disk: `rename` a capture to its dot name or back, `delete folder` a capture's dot
    folder, or `delete file` a debug picture's .png or .json, always directly inside `folder`."""
    _check(action, folder, name, new_name)
    if action == "rename":
        if os.path.lexists(folder / new_name):  # renaming a folder onto an empty one would silently replace it on macOS and Linux
            raise FileExistsError(f"{new_name} is already there")
        os.rename(folder / name, folder / new_name)
    elif action == "delete folder":
        shutil.rmtree(folder / name)
    else:
        os.unlink(folder / name)


# The settings' values

@functools.cache
def default(name: str) -> int:
    """The declared default of `screenshots_kept` or `debug_pictures_kept`, written in settings.yaml only."""
    from leafpeek.host.settings import core_setting  # here, so that loading leafpeek.frames does not load the host

    return core_setting(name).default


def current(get: Callable[[], Any] | None, name: str) -> int:
    """The value `get` gives now; the default when there is no function, it raises, or what it gives is not a whole number of at
    least 1 (True and False are refused too, though Python counts them as whole numbers)."""
    try:
        value = get() if get is not None else None
    except Exception:
        log.exception("the setting %s could not be read; using its default", name)
        return default(name)
    return value if type(value) is int and value >= 1 else default(name)


# What is counted

def _capture_key(name: str) -> tuple[datetime, int] | None:
    found = _COUNTED.fullmatch(name)
    when = found and _when(found[1], found[2])
    return None if not when else (when, int(found[3] or 1))


def _entries(folder: Path) -> dict[str, os.DirEntry]:
    with os.scandir(folder) as found:
        return {e.name: e for e in found}


def _holds_only_its_picture(path: Path) -> bool:
    """Rule 3: exactly the regular files recording.jsonl and frames/000001.png and the folder frames, none of them a link."""
    try:
        top, frames = _entries(path), _entries(path / "frames")
        return (top.keys() == {recording.ENTRIES_FILE, "frames"} and top[recording.ENTRIES_FILE].is_file(follow_symlinks=False)
                and top["frames"].is_dir(follow_symlinks=False)
                and frames.keys() == {"000001.png"} and frames["000001.png"].is_file(follow_symlinks=False))
    except OSError:
        return False


def _header(path: Path) -> tuple[dict | None, bool]:
    """A recording's header (with about.json merged in), and whether it has a frame entry; None when it cannot be read."""
    try:
        entries = list(recording.read_entries(path))  # the only way this module reads a recording
    except (recording.RecordingError, ValueError, OSError):
        return None, False
    if not entries:
        return None, False
    return entries[0], any(e.get("type") == "frame" for e in entries[1:])


def _counted_note(header: dict) -> bool:
    note = header.get("notes")
    return isinstance(note, str) and note in CAPTURE_NOTES


def _unsorted(header: dict) -> bool:
    return header.get("category") in (None, "")


def _passes(path: Path) -> bool:
    """Rules 3 to 5: only its picture, a readable Capture recording with its frame, and no category."""
    if not _holds_only_its_picture(path):
        return False
    header, framed = _header(path)
    return header is not None and framed and _counted_note(header) and _unsorted(header)


def counted_captures(folder: Path) -> list[str]:
    """The captures the limit counts in the recordings folder `folder`, oldest first. Names are checked before anything is read."""
    try:
        found = _entries(folder)
    except OSError:  # no recordings folder yet
        return []
    named = {n: key for n, e in found.items()
             if not n.startswith(".") and e.is_dir(follow_symlinks=False) and (key := _capture_key(n)) is not None}
    return sorted((n for n in named if _passes(folder / n)), key=named.__getitem__)


def counted_pictures(folder: Path) -> list[str]:
    """The debug pictures the limit counts in the debug folder `folder`, by their name without .png or .json, oldest first: both
    files there, regular files, under a name with a real time in it."""
    try:
        files = {n for n, e in _entries(folder).items() if e.is_file(follow_symlinks=False)}
    except OSError:
        return []
    stems = {n[:-4] for n in files if n.endswith(".png")} & {n[:-5] for n in files if n.endswith(".json")}
    keyed = {s: key for s in stems if (key := picture_key(s)) is not None}
    return sorted(keyed, key=lambda s: (keyed[s], s))


# Deleting

def _delete_capture(folder: Path, name: str) -> bool:
    """Renames it to its dot name, checks it again, and deletes it; renames it back when it no longer passes (it was sorted
    meanwhile). Returns whether it was deleted. An OSError means it was not (or, from the last step, not wholly)."""
    dot = f".{name}.deleting"
    _change("rename", folder, name, dot)
    if not _passes(folder / dot):
        try:
            _change("rename", folder, dot, name)
            log.info("the capture %s changed while it was being deleted, and is kept", name)
        except OSError as error:
            log.warning("the capture %s changed while it was being deleted; %s could not be renamed back (%s), so it is left as it is "
                        "and kept", name, dot, error)
        return False
    _change("delete folder", folder, dot)
    return True


def _delete_picture(folder: Path, stem: str) -> None:
    _change("delete file", folder, f"{stem}.png")  # the picture first: stopped half-way, only the small .json is left
    _change("delete file", folder, f"{stem}.json")


def _apply(kind: str, counted: list[str], kept: int, just: str | None, delete: Callable[[str], bool]) -> list[str]:
    over = len(counted) - kept
    if over <= 0:
        return []
    deleted, failed, kept_back = [], [], 0
    for name in counted[:min(over, BOUND)]:  # the one just written, or one that fails, is not replaced by a newer one
        if name == just:
            continue
        try:
            if delete(name):
                deleted.append(name)
            else:
                kept_back += 1
        except OSError as error:
            failed.append(f"{name} ({error.strerror or error})")
    left = len(counted) - len(deleted) - kept_back - kept
    if deleted:
        log.info("kept %d %s; deleted the oldest: %s%s", kept, kind, ", ".join(deleted),
                 f"; {len(deleted)} deleted, {left} more over the limit are left for later" if left > 0 else "")
    if failed:
        log.warning("could not delete the oldest %s: %s", kind, ", ".join(failed))
    return deleted


def captures(folder: Path, kept: int, just: str | None = None) -> list[str]:
    """Deletes the oldest unsorted captures in the recordings folder `folder` beyond `kept`, at most BOUND, never `just` (the capture
    just written). Returns the names deleted."""
    with _captures_lock:
        return _apply("captures", counted_captures(folder), kept, just, lambda name: _delete_capture(folder, name))


def debug_pictures(folder: Path, kept: int, just: str | None = None) -> list[str]:
    """The same for the debug folder `folder`; `just` is the picture just written, without .png or .json."""

    def delete(stem: str) -> bool:
        _delete_picture(folder, stem)
        return True

    with _pictures_lock:
        return _apply("debug pictures", counted_pictures(folder), kept, just, delete)


def _meant_to_be_kept(path: Path) -> bool:
    """A leftover shows it was meant to be kept when it holds anything besides recording.jsonl, frames and frames/000001.png, or its
    recording.jsonl gives a category."""
    try:
        top = _entries(path)
        frames = _entries(path / "frames") if "frames" in top and top["frames"].is_dir(follow_symlinks=False) else None
    except OSError:
        return True
    if not top.keys() <= {recording.ENTRIES_FILE, "frames"} or "frames" in top and frames is None:
        return True
    if frames is not None and not frames.keys() <= {"000001.png"}:
        return True
    if any(not e.is_file(follow_symlinks=False) for e in [top.get(recording.ENTRIES_FILE), (frames or {}).get("000001.png")] if e):
        return True
    header, _ = _header(path)
    return header is not None and not _unsorted(header)


def leftovers(folder: Path) -> None:
    """Handles the `.capture-….deleting` folders left by a deletion that stopped: renamed back when they show they were meant to be
    kept, otherwise deleted."""
    with _captures_lock:
        try:
            found = _entries(folder)
        except OSError:
            return
        for dot, entry in sorted(found.items()):
            if not (match := _DOT.fullmatch(dot)) or not entry.is_dir(follow_symlinks=False):
                continue
            try:
                if _meant_to_be_kept(folder / dot):
                    _change("rename", folder, dot, match[1])
                    log.info("renamed %s back to %s: it holds more than its picture, or has a category", dot, match[1])
                else:
                    _change("delete folder", folder, dot)
                    log.info("deleted the leftover %s of a deletion that stopped", dot)
            except FileExistsError:
                log.warning("%s is left as it is: it was to be renamed back, but %s is taken", dot, match[1])
            except OSError as error:
                log.warning("could not handle the leftover %s (%s)", dot, error.strerror or error)


def at_start(data: Path, captures_kept: int, pictures_kept: int) -> None:
    """What `leafpeek run` does when it starts: leftovers, then both limits, in the data folder `data`. Never raises."""
    for what, apply in (("leftover deletions", lambda: leftovers(data / "recordings")),
                        ("capture", lambda: captures(data / "recordings", captures_kept)),
                        ("debug picture", lambda: debug_pictures(data / "debug", pictures_kept))):
        try:
            apply()
        except Exception:
            log.exception("the %s limit could not be applied at start", what)
