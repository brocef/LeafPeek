"""Fixed game data, each table with its source (design section 11).

`items.json`, `maps.json` and `equipment.json` are made together by `leafpeek tables update` from one set of OSMS Data
Explorer's files, and each carries that set's generation id. A run stopped between moving two of them into place leaves
tables that do not belong together, so they are used only when all three have the same id (`check_generation`). The other
files here are not covered: `pictures.json`, and `shared-icons.json`, which `leafpeek tables icons` makes."""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

GENERATED = ("items.json", "maps.json", "equipment.json")
HERE = Path(__file__).parent
# One item or map on OSMS Data Explorer's site, by the site's tab and the game's ID, in the form that its "Copy link" button gives
OSMS_PAGE = "https://osmsdataexplorer.com/#{}?q=id%3A{}"


def straight(name: str) -> str:
    """The name with every curly apostrophe (U+2019) as a straight one. Two maps and five items are written with the curly one
    ("Zelya\N{RIGHT SINGLE QUOTATION MARK}s Home"), which none of the game's letters that LeafPeek knows has, so the tables are
    looked up by names in this form. No two names become the same by it (tests/test_curly_apostrophe.py)."""
    return name.replace("\N{RIGHT SINGLE QUOTATION MARK}", "'")


def generations(folder: Path) -> dict[str, str | None]:
    """Each generated table's generation id, None when it has none or cannot be read."""
    found: dict[str, str | None] = {}
    for name in GENERATED:
        try:
            about = json.loads((folder / name).read_text(encoding="utf-8")).get("about")
            found[name] = about.get("generation") if isinstance(about, dict) and isinstance(about.get("generation"), str) else None
        except (OSError, ValueError, AttributeError):
            found[name] = None
    return found


def check_generation(folder: Path = HERE) -> None:
    """Raises ValueError, naming each table's generation id, unless all three tables have one and it is the same. Checked once
    for this package's own folder; every loader of the three calls it before reading its table."""
    if folder == HERE:
        _checked_here()
    else:
        _check(folder)


def _check(folder: Path) -> None:
    found = generations(folder)
    if None in found.values() or len(set(found.values())) != 1:
        ids = ", ".join(f"{name} {found[name] or 'none'}" for name in GENERATED)
        raise ValueError(f"the game tables were not all made by one run of `leafpeek tables update` ({ids}); run it again")


@cache
def _checked_here() -> None:
    _check(HERE)
