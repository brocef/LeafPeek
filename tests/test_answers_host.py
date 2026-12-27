"""The host's answer books (tools/answers_host.py): Python still answers as they say, a difference is found and told with its place, and nothing private gets into them."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import answers_host as book  # noqa: E402
import answers_host_made as made  # noqa: E402

PARTS = 6


@pytest.fixture(scope="module")
def books():
    return {name: book.read(name) for name in book.BOOKS}


@pytest.mark.parametrize("name", list(book.BOOKS))
@pytest.mark.parametrize("part", range(PARTS))  # side by side
def test_python_answers_as_the_book_says(books, name, part):
    cases = books[name][part::PARTS]
    assert cases and list(book.differences(cases, book.drawings_of(books[name]))) == []


@pytest.mark.parametrize("name", list(book.BOOKS))
def test_the_book_has_the_cases_that_are_made_up_and_is_small(books, name):
    assert [case["case"] for case in books[name]] == [case["case"] for case in made.CASES[name]()]
    assert book.BOOKS[name].stat().st_size < book.LARGEST


@pytest.mark.parametrize("name", list(book.BOOKS))
def test_the_books_hold_nothing_of_a_player_or_a_computer(books, name):
    for case in books[name]:
        book.refuse(case)


def _one(books, name, do):
    return copy.deepcopy(next(case for case in books[name] if case["do"] == do))


@pytest.mark.parametrize("name, do, change, place", [
    ("settings", "file", lambda answer: answer["steps"][0]["values"].update(font_set="windows"), "steps[0].values.font_set"),
    ("settings", "declarations", lambda answer: answer["problems"].append("one more"), "problems"),
    ("plugin-protocol", "draw", lambda answer: answer["view"].pop("data"), "view.data"),
    ("plugin-protocol", "changed", lambda answer: answer.update(refused="another reason"), "refused"),
    ("host-process", "session", lambda answer: answer[0]["view"].update(scale=1.0), "[0].view.scale")])  # 1.0 is not 1
def test_another_answer_is_told_with_its_place(books, name, do, change, place):
    case = _one(books, name, do)
    change(case["answer"])
    assert list(book.differences([case], book.drawings_of(books[name]))) == [f"{case['case']}: {place}"]


@pytest.mark.parametrize("name", ["settings", "plugin-protocol"])
def test_written_again_the_book_is_the_same(books, tmp_path, name):
    few = [case for case in books[name][::40] if case["do"] != "changed"]
    book.write(name, few, tmp_path / "again.gz")
    assert book.read(name, tmp_path / "again.gz") == few  # not the packed bytes, which depend on the computer's zlib


@pytest.mark.parametrize("given, why", [
    ({"message": {"values": {"character_name": {"value": "Somebody", "read_at": 1.0}}}}, "a name"), ({"message": {"seller": "Somebody", "title": "Made-up wares"}}, "a name"),
    ({"message": {"seller": "Seller A", "title": "Wares of somebody"}}, "a name"), ({"message": {"members": ["Hero A", "Somebody"]}}, "a name"),
    ({"message": str(Path.home() / "somewhere")}, "a folder"), ({"message": book.ROOT.as_posix().upper()}, "a folder"),
    ({"message": "http://192.168." + "7.9:8000/"}, "an address"), ({"message": "10." + "0.0.7"}, "an address"), ({"message": "172." + "20.1.2"}, "an address")])
def test_what_is_private_is_refused_and_not_told(tmp_path, given, why):
    with pytest.raises(ValueError, match=f"^bad: it has {why} .*Nothing was written$") as error:
        book.write("plugin-protocol", [{"case": "bad", "do": "draw", "given": given}], tmp_path / "book.gz")
    assert "Somebody" not in str(error.value) and not list(tmp_path.iterdir())


def test_made_up_names_and_other_numbers_with_dots_are_taken():
    book.refuse({"case": "good", "given": {"seller": "Seller A", "title": "Made-up wares", "members": ["Hero A", "Hero B2"], "x": "0.3.0, 127.0.0.1, 1.10.20.30.40"}})


def test_two_cases_of_one_name_are_refused(tmp_path):
    with pytest.raises(ValueError, match="one name"):
        book.write("settings", [{"case": "a", "do": "parse", "given": {"text": ""}}] * 2, tmp_path / "book.gz")
