"""The guard test: every capture the repository names (in a test, a comment, a document or a work item) must exist in the owner's
recordings and be sorted, so that the screenshot limit can never delete it and a test that reads it never silently skips.

Example names in tests are built from parts, so that this search does not find them. A new example name written out whole goes on
EXAMPLES."""

import os
import re
from pathlib import Path

import pytest

from leafpeek.frames import data, recording

REPOSITORY = Path(__file__).parents[1]
LEFT_OUT = {".git", ".venv", "__pycache__", ".pytest_cache"}  # pytest keeps test identifiers, such as a name joined to a frame, in its cache
NAME = re.compile(rb"capture-[0-9]{8}-[0-9]{6}(?:-[0-9]+)?")
EXAMPLES = {  # names that are not real captures: examples in the spec of the screenshot limit, and the length of a name in test_clips.py
    "capture-20261201-000001", "capture-20261201-000001-2", "capture-20261201-000001-3", "capture-20261201-000009",
    "capture-20261207-101010",
}
NONE_HERE = "none of the captures the repository names is in this computer's recordings"


def named_captures(repository: Path) -> set[str]:
    """Every capture name written in a file of the repository, except the examples."""
    found = set()
    for folder, folders, files in os.walk(repository):
        folders[:] = [f for f in folders if f not in LEFT_OUT]
        for name in files:
            try:
                found.update(m.decode() for m in NAME.findall((Path(folder) / name).read_bytes()))
            except OSError:
                continue
    return found - EXAMPLES


def _category(path: Path) -> str:
    entries = recording.read_entries(path)
    header = next(entries, {})
    entries.close()
    return str(header.get("category") or "")


def check(names: set[str], recordings: Path) -> str | list[str]:
    """The reason to skip (none of the names is there: a computer without the owner's recordings), or what is wrong with each name."""
    if not any((recordings / name).is_dir() for name in names):
        return NONE_HERE
    problems = []
    for name in sorted(names):
        path = recordings / name
        if not path.is_dir():
            problems.append(f"{name}: missing")
            continue
        try:
            category = _category(path)
        except (OSError, ValueError, recording.RecordingError) as error:
            problems.append(f"{name}: cannot be read ({error})")
            continue
        if not category:
            problems.append(f"{name}: not sorted (give it a category with `leafpeek recording describe {name} --category ...`)")
    return problems


@pytest.mark.owner_data
def test_every_capture_the_repository_names_is_there_and_sorted():
    found = check(named_captures(REPOSITORY), data.recordings_folder())
    if isinstance(found, str):
        pytest.skip(found)
    assert not found, "captures the repository names must exist and have a category:\n" + "\n".join(found)


# The test of the test, in temporary folders, with names built from parts.

def _name(n):
    return f"capture-{20300101:08}-{n:06}"


def _capture(recordings, name, category=""):
    with recording.RecordingWriter(recordings / name, notes="test") as writer:
        pass
    if category:
        (writer.path / "about.json").write_text(f'{{"category": "{category}"}}')


@pytest.fixture
def repository(tmp_path):
    folder = tmp_path / "repository"
    (folder / "tests").mkdir(parents=True)
    (folder / "tests" / "test_x.py").write_text(f"A = '{_name(1)}'\nB = '{_name(2)}'\n")
    (folder / "docs.md").write_text(f"see {_name(3)}\n")
    (folder / ".git").mkdir()
    (folder / ".git" / "x").write_text(f"{_name(9)}\n")  # left out
    return folder


def test_the_search_finds_names_outside_the_left_out_folders(repository):
    assert named_captures(repository) == {_name(1), _name(2), _name(3)}


def test_all_named_captures_there_and_sorted_pass(repository, tmp_path):
    recordings = tmp_path / "recordings"
    for n in (1, 2, 3):
        _capture(recordings, _name(n), "map-change")
    assert check(named_captures(repository), recordings) == []


def test_an_unsorted_named_capture_fails(repository, tmp_path):
    recordings = tmp_path / "recordings"
    for n, category in ((1, "map-change"), (2, ""), (3, "shop")):
        _capture(recordings, _name(n), category)
    found = check(named_captures(repository), recordings)
    assert len(found) == 1 and found[0].startswith(f"{_name(2)}: not sorted")


def test_a_missing_named_capture_fails_when_the_others_are_there(repository, tmp_path):
    recordings = tmp_path / "recordings"
    for n in (1, 3):
        _capture(recordings, _name(n), "map-change")
    assert check(named_captures(repository), recordings) == [f"{_name(2)}: missing"]


def test_an_empty_recordings_folder_skips(repository, tmp_path):
    recordings = tmp_path / "recordings"
    recordings.mkdir()
    assert check(named_captures(repository), recordings) == NONE_HERE
