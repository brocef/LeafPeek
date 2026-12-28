"""The answer book of the words behind `leafpeek` for the Rust program (`tools/answers_words.py`)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import answers  # noqa: E402
import answers_words  # noqa: E402
from leafpeek import cli  # noqa: E402


@pytest.mark.skipif(sys.platform == "win32", reason="the book has what Python answers on a Mac, and on Windows paths, line ends, the words of errors and a few pixels are others; Rust is compared with it on both")
def test_python_still_gives_the_book_s_answers(monkeypatch):
    monkeypatch.setenv("COLUMNS", "80")  # the book sets it for each case; this puts it back afterwards
    asked = [json.loads(line) for line in answers.lines_of(answers_words.BOOK.name)]
    parser = answers_words.parser()
    assert [one["words"] for one in asked if json.loads(json.dumps(answers_words.answer(parser, one["words"], one["width"]))) != one["answer"]] == []


def test_every_command_is_in_the_book_or_for_leafpeek_s_developers_alone():
    assert {command[0] for command in cli._commands()} == {*answers_words.CASES, *answers_words.OURS}
