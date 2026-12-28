"""The answer book of recordings (tools/answers_recordings.py): Python still answers as it says, a difference is found and told with its place, and nothing private gets in."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import answers_recordings as book  # noqa: E402
import answers_recordings_made as made  # noqa: E402

PARTS = 6


@pytest.fixture(autouse=True)
def folders_of_the_cases(tmp_path_factory, monkeypatch):
    """The cases delete recordings, which the tests may do only in a folder of pytest's own."""
    monkeypatch.setattr(book.tempfile, "tempdir", str(tmp_path_factory.mktemp("cases")))


@pytest.fixture(scope="module")
def cases():
    return book.read()


@pytest.mark.parametrize("part", range(PARTS))  # side by side
def test_python_answers_as_the_book_says(cases, part):
    mine = cases[part::PARTS]
    assert mine and list(book.differences(mine)) == []


def test_the_book_has_the_cases_that_are_made_and_is_small(cases):
    assert [(case["case"], case["given"]) for case in cases] == [(case["case"], json.loads(json.dumps(case["given"]))) for case in made.cases()]
    assert book.BOOK.stat().st_size < book.LARGEST


def test_the_book_holds_nothing_of_a_player_or_a_computer(cases):
    for case in cases:
        book.look(case)


@pytest.mark.parametrize("name, change, place", [
    ("folder: a recording is written and read", lambda answer: answer[0]["said"].update(start=100), "[0].said.start"),  # 100 is not 100.0
    ("clips: the seconds before and after", lambda answer: answer[-1].update(saving="x"), "saving"),
    ("distinct: a threshold of 0", lambda answer: answer.append(True), ""),
    ("parts: exact", lambda answer: answer[1]["pixels"].update(bgr="00"), "[1].pixels.bgr")])
def test_another_answer_is_told_with_its_place(cases, name, change, place):
    case = copy.deepcopy(next(case for case in cases if case["case"] == name))
    change(case["answer"])
    (told,) = book.differences([case])
    assert told.startswith(f"{name}: ") and place in told


def test_written_again_the_book_is_the_same(cases, tmp_path):
    book.write(cases[::25], tmp_path / "again.gz")
    assert book.read(tmp_path / "again.gz") == cases[::25]  # not the packed bytes, which depend on the computer's zlib


@pytest.mark.parametrize("files, why", [
    ({"r/labels.jsonl": {"text": '{"frame": "x"}\n{"frame": "a", "values": {"character_name": "Somebody"}}\n'}}, "a name"),
    ({"r/recording.jsonl": {"text": json.dumps({"notes": str(Path.home() / "somewhere")})}}, "a folder")])
def test_what_is_private_is_refused_inside_a_file_too(tmp_path, files, why):
    with pytest.raises(ValueError, match=f"^bad: it has {why} .*Nothing was written$") as error:
        book.write([{"case": "bad", "do": "folder", "given": {"files": files, "steps": []}}], tmp_path / "book.gz")
    assert "Somebody" not in str(error.value) and not list(tmp_path.iterdir())


def test_the_old_versions_wrote_what_0_3_writes():
    """But for their number and the packing of the pictures: so a reader of one format reads them all."""
    told = []
    for version in ("0.1.0", "0.2.0", "0.3.0"):
        files = json.loads((made.OLD / f"{version}.json").read_text(encoding="utf-8"))
        told.append({name: file["text"].replace(f'"leafpeek": "{version}"', "") if "text" in file else None for name, file in files.items()})
    assert told[0] == told[1] == told[2]
