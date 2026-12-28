"""The guard test: every capture the repository names (in a test, a comment, a document or a work item) must exist in the owner's
recordings and be sorted, so that the screenshot limit can never delete it and a test that reads it never silently skips.

Each named capture belongs to the computer it was made on (spec decision 10 of "LeafPeek's tests pass on Windows"): the Mac,
unless it is listed in WINDOWS_CAPTURES. Each computer checks only its own, and a capture's recording header must agree.

Example names in tests are built from parts, so that this search does not find them. A new example name written out whole goes on
EXAMPLES."""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

from leafpeek import platform
from leafpeek.frames import data, recording

REPOSITORY = Path(__file__).parents[1]
# pytest keeps test identifiers, such as a name joined to a frame, in its cache; Node's packages and Next.js's build are not ours
LEFT_OUT = {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules", ".next", "rust"}  # every capture that rust/ names is made up
MADE_UP = {"answers_recordings_made.py", "answers_recordings_old.py"}  # make the captures of the Rust version's tests
NAME = re.compile(rb"capture-[0-9]{8}-[0-9]{6}(?:-[0-9]+)?")
EXAMPLES = {  # names that are not real captures: examples in the spec of the screenshot limit, the length of a name in test_clips.py, and mockups
    "capture-20261201-000001", "capture-20261201-000001-2", "capture-20261201-000001-3", "capture-20261201-000009",
    "capture-20261207-101010",
    "capture-20261215-142210",  # a made-up name in the overlay redesign's mockups (foundation.html, play.html)
}
# Named captures made on the Windows PC; every other named capture was made on the Mac.
WINDOWS_CAPTURES = {
    "capture-20261212-133543",  # a shop (named in part 4's comment)
    "capture-20261213-174125",  # Forgotten Hollow's dust stage (named in the Party Quester item's request)
    "capture-20261213-174133",
    "capture-20261213-174140",
}
NONE_HERE = "none of the captures the repository names for this computer is in its recordings"


def named_captures(repository: Path) -> set[str]:
    """Every capture name written in a file of the repository, except the examples."""
    found = set()
    for folder, folders, files in os.walk(repository):
        folders[:] = [f for f in folders if f not in LEFT_OUT]
        for name in files:
            if name in MADE_UP:
                continue
            try:
                found.update(m.decode() for m in NAME.findall((Path(folder) / name).read_bytes()))
            except OSError:
                continue
    return found - EXAMPLES


def _header(path: Path) -> dict:
    entries = recording.read_entries(path)
    header = next(entries, {})
    entries.close()
    return header


def computer_of(name: str, windows: set[str]) -> str:
    """The computer a named capture was made on, as `platform.here()` names it."""
    return "windows" if name in windows else "mac"


def check(names: set[str], recordings: Path, here: str | None, windows: set[str]) -> str | list[str]:
    """For the names belonging to computer `here` (those in `windows` to "windows", the rest to "mac"): the reason to skip (none
    of them is there: a computer without the owner's recordings), or what is wrong with each."""
    names = {name for name in names if computer_of(name, windows) == here}
    if not any((recordings / name).is_dir() for name in names):
        return NONE_HERE
    problems = []
    for name in sorted(names):
        path = recordings / name
        if not path.is_dir():
            problems.append(f"{name}: missing")
            continue
        try:
            header = _header(path)
        except (OSError, ValueError, recording.RecordingError) as error:
            problems.append(f"{name}: cannot be read ({error})")
            continue
        made_on = header.get("platform")
        if made_on and made_on != here:
            problems.append(f"{name}: made on {made_on}, but the repository lists it as {here}'s (see WINDOWS_CAPTURES)")
        if not str(header.get("category") or ""):
            problems.append(f"{name}: not sorted (give it a category with `leafpeek recording describe {name} --category ...`)")
    return problems


@pytest.mark.owner_data
def test_every_capture_the_repository_names_is_there_and_sorted():
    found = check(named_captures(REPOSITORY), data.recordings_folder(), platform.here(), WINDOWS_CAPTURES)
    if isinstance(found, str):
        pytest.skip(found)
    assert not found, "captures the repository names must exist and have a category:\n" + "\n".join(found)


# The test of the test, in temporary folders, with names built from parts.

def _name(n):
    return f"capture-{20300101:08}-{n:06}"


HERE = platform.system_name()  # what a recording made by these tests says in its header


def mine(names):
    """The arguments of `check` that give every one of `names` to this computer."""
    return HERE, set(names) if HERE == "windows" else set()


def _capture(recordings, name, category=""):
    with recording.RecordingWriter(recordings / name, notes="test") as writer:
        pass
    if category:
        (writer.path / "about.json").write_text(f'{{"category": "{category}"}}', encoding="utf-8")


@pytest.fixture
def repository(tmp_path):
    folder = tmp_path / "repository"
    (folder / "tests").mkdir(parents=True)
    (folder / "tests" / "test_x.py").write_text(f"A = '{_name(1)}'\nB = '{_name(2)}'\n", encoding="utf-8")
    (folder / "docs.md").write_text(f"see {_name(3)}\n", encoding="utf-8")
    (folder / ".git").mkdir()
    (folder / ".git" / "x").write_text(f"{_name(9)}\n", encoding="utf-8")  # left out
    return folder


def test_the_search_finds_names_outside_the_left_out_folders(repository):
    assert named_captures(repository) == {_name(1), _name(2), _name(3)}


def test_all_named_captures_there_and_sorted_pass(repository, tmp_path):
    recordings = tmp_path / "recordings"
    for n in (1, 2, 3):
        _capture(recordings, _name(n), "map-change")
    assert check(named_captures(repository), recordings, *mine(named_captures(repository))) == []


def test_an_unsorted_named_capture_fails(repository, tmp_path):
    recordings = tmp_path / "recordings"
    for n, category in ((1, "map-change"), (2, ""), (3, "shop")):
        _capture(recordings, _name(n), category)
    found = check(named_captures(repository), recordings, *mine(named_captures(repository)))
    assert len(found) == 1 and found[0].startswith(f"{_name(2)}: not sorted")


def test_a_missing_named_capture_fails_when_the_others_are_there(repository, tmp_path):
    recordings = tmp_path / "recordings"
    for n in (1, 3):
        _capture(recordings, _name(n), "map-change")
    assert check(named_captures(repository), recordings, *mine(named_captures(repository))) == [f"{_name(2)}: missing"]


def test_an_empty_recordings_folder_skips(repository, tmp_path):
    recordings = tmp_path / "recordings"
    recordings.mkdir()
    assert check(named_captures(repository), recordings, *mine(named_captures(repository))) == NONE_HERE


def test_only_the_captures_of_this_computer_are_checked(repository, tmp_path):
    """Spec decision 10: a computer holding one capture of its own does not report the other computer's as missing."""
    recordings = tmp_path / "recordings"
    _capture(recordings, _name(3), "shop")
    here, _ = mine([])
    other = "mac" if here == "windows" else "windows"
    own = {_name(3)}
    windows = own if here == "windows" else {_name(1), _name(2)}
    assert check(named_captures(repository), recordings, here, windows) == []  # _name(1) and _name(2) are the other's
    assert check(named_captures(repository), recordings, other, windows) == NONE_HERE


def test_a_capture_listed_for_the_wrong_computer_is_caught(repository, tmp_path):
    recordings = tmp_path / "recordings"
    for n in (1, 2, 3):
        _capture(recordings, _name(n), "map-change")
    names = named_captures(repository)
    here = HERE
    wrong = "mac" if here == "windows" else "windows"
    found = check(names, recordings, wrong, names if wrong == "windows" else set())  # every header says `here`
    assert len(found) == 3 and all(f"made on {here}, but the repository lists it as {wrong}'s" in line for line in found)
