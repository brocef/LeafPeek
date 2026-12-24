"""The kept drawings of both plugins' cards (tests/data/overview-cards.json), which tests/test_overview_in_browser.py measures on the page, are what the plugins draw today. After a
change that is meant, `python tests/test_overview_cards.py` writes them anew."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEPT = HERE / "data" / "overview-cards.json"
ABOUT = ("Both cards that LeafPeek's own plugins give for the Overview, in every state that they have, as the view holds them (`overview`). Shops, sellers and numbers are invented. "
         "Written by python tests/test_overview_cards.py")

if __name__ == "__main__":
    sys.path[:0] = [str(HERE.parent), str(HERE)]

import test_progression_overview  # noqa: E402


def drawn(folder):
    """Each card's states, by the plugin's name. `folder` is a new and empty one."""
    return {"progression_tracker": test_progression_overview.drawn(folder)}


def test_the_kept_drawings_are_today_s(tmp_path):
    kept = json.loads(KEPT.read_text(encoding="utf-8"))
    for plugin, states in drawn(tmp_path).items():
        assert list(kept[plugin]) == list(states)
        for state, parts in states.items():
            assert kept[plugin][state] == json.loads(json.dumps(parts)), f"{plugin}, {state}. If it is meant: python tests/test_overview_cards.py"


def write(folder):
    kept = {"about": ABOUT, "market_analyzer": json.loads(KEPT.read_text(encoding="utf-8"))["market_analyzer"], **drawn(folder)}
    one_line = lambda value: json.dumps(value, ensure_ascii=False)  # noqa: E731
    plugins = [f"{one_line(name)}: {{\n" + ",\n".join(f"  {one_line(state)}: {one_line(parts)}" for state, parts in states.items()) + "}" for name, states in kept.items() if name != "about"]
    KEPT.write_text("{" + ",\n ".join([f'"about": {one_line(ABOUT)}', *plugins]) + "}\n", encoding="utf-8")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as made:
        write(Path(made))
