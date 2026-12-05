"""The rules scan (design section 2): LeafPeek's own code must name no forbidden system function."""

from pathlib import Path

from leafpeek import cli
from leafpeek.tools import rules

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "rules"


def test_leafpeek_names_no_forbidden_function():
    assert rules.scan(ROOT / "leafpeek") == []


def test_a_forbidden_name_is_found_with_its_file_and_line():
    matches = rules.scan(FIXTURES)
    assert [(m.path.name, m.line, m.name) for m in matches] == [("forbidden_example.py", 1, "CGEventPost")]


def test_names_match_as_whole_words_only():
    assert rules.find_names("my_CGEventPostLater = 1") == []
    assert rules.find_names("Quartz.CGEventPost(x)") == ["CGEventPost"]


def test_command_exit_codes(capsys):
    assert cli.main(["check-rules", str(ROOT / "leafpeek")]) == 0
    assert cli.main(["check-rules", str(FIXTURES)]) == 1
    assert "forbidden_example.py:1" in capsys.readouterr().out
