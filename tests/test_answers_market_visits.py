"""The book of the Market Analyzer's visits (tools/answers_market_visits.py). That Python still answers as it says is asked by `check` there, which plays the tests of the
book again: the same tests that this run plays anyway."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import answers_market_visits as book  # noqa: E402


def test_the_book_has_runs_of_every_kind_and_every_function():
    lines = [json.loads(them[0]) for them in book.read().values()]
    assert {line["of"] for line in lines if "run" in line} == {"visits", "checks", "listed", "hovers", "under"}
    assert {line["function"] for line in lines if "function" in line} == {*book.FUNCTIONS, *book.MADE, "needing_a_hover", "deal_colours", "widths"}


def test_python_answers_the_made_questions_as_the_book_says():
    made = {name: lines for name, lines in book.read().items() if json.loads(lines[0]).get("test") == "made"}
    assert made == book.questions()


def test_no_name_in_it_is_a_player_s():
    assert book.strange(line for lines in book.read().values() for line in lines) == 0


def test_a_strange_name_is_counted_wherever_it_stands():
    lines = [{"do": "see", "value": {"seller": "Somebody", "title": "Made-up wares"}}, {"then": {"visits": {"0": {"player": "Somebody"}}, "stocked": [["Somebody", None]]}}]
    assert book.strange(map(json.dumps, lines)) == 3


def test_runs_are_kept_until_each_branch_is_taken_often_enough():
    one, two, three = {("a", 1, 1, 2)}, {("a", 1, 1, 3)}, {("a", 1, 1, 2), ("a", 1, 1, 3)}
    assert book.chosen([("one", one, 10), ("two", two, 10), ("both", three, 10)], times=1) == {"both"}
    assert book.chosen([("one", one, 10), ("two", two, 10), ("both", three, 10)], times=2) == {"one", "two", "both"}
    assert book.chosen([("long", one, 9000), ("short", one, 10), ("nothing", set(), 10)], times=1) == {"short"}


def test_lines_belong_to_the_run_before_them():
    lines = ['{"run":"a (1)","of":"visits","taken":[["x",1,2,3]]}\n', '{"do":"see"}\n', '{"function":"news","answer":true,"test":"t"}\n', '{"run":"a (2)","of":"checks"}\n']
    found = list(book.parts(lines))
    assert [(name, taken, len(them)) for name, taken, them in found] == [("a (1) visits", {("x", 1, 2, 3)}, 2), ('{"function":"news","answer":true,"test":"t"}', set(), 1),
                                                                         ("a (2) checks", set(), 1)]
