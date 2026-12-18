"""Every place that tells a person LeafPeek's version says the same one (CONTRIBUTING.md, "Making a version"): the number in
`leafpeek/__init__.py`, the package built from pyproject.toml, the README, and the version's release notes."""

from __future__ import annotations

import ast
import re
import tomllib
from pathlib import Path

import leafpeek

ROOT = Path(__file__).resolve().parent.parent
NOTES = "docs/release-notes/v{}.md"


def text(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def test_the_version_is_three_whole_numbers():
    """The Git tag, the release notes' file name and Python's packaging tools all take this form as it is."""
    assert re.fullmatch(r"(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}", leafpeek.__version__)


def test_the_built_package_takes_its_version_from_the_one_place_it_is_written():
    """setuptools reads `attr` from the source without importing it only while the value is a plain string. With anything else it
    imports the package, which fails where its dependencies are not installed."""
    found = tomllib.loads(text("pyproject.toml"))
    assert "version" not in found["project"] and found["project"]["dynamic"] == ["version"]
    assert found["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "leafpeek.__version__"}

    written = [statement.value for statement in ast.parse(text("leafpeek/__init__.py")).body if isinstance(statement, ast.Assign)
               and any(isinstance(target, ast.Name) and target.id == "__version__" for target in statement.targets)]
    assert [value.value for value in written if isinstance(value, ast.Constant)] == [leafpeek.__version__] and len(written) == 1


def test_the_readme_names_this_version_and_its_release_notes():
    readme = text("README.md")
    assert set(re.findall(r"\bversion (\d+\.\d+\.\d+)", readme)) == {leafpeek.__version__}
    assert set(re.findall(r"docs/release-notes/v[^)\s]*", readme)) == {NOTES.format(leafpeek.__version__)}


def test_this_version_has_release_notes_under_its_own_number():
    notes = ROOT / NOTES.format(leafpeek.__version__)
    assert notes.is_file(), f"write {notes.relative_to(ROOT).as_posix()} (CONTRIBUTING.md, \"Making a version\")"
    assert notes.read_text(encoding="utf-8").splitlines()[0] == f"# LeafPeek {leafpeek.__version__}"
