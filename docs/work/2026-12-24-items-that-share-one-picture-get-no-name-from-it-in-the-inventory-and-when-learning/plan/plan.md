# Plan

| Step | Files | Proved by |
|---|---|---|
| 1. The list: `pictures` in `shared-icons.json`, and what changed in it | `leafpeek/tools/item_icons.py`, `leafpeek/tables/shared-icons.json` | 1 |
| 2. `icons.name_in_tab(name, tab)`: the one rule for a name from a picture | `leafpeek/tables/icons.py`, `leafpeek/builtin/inventory.py`, `leafpeek/engine/learning.py` | 2, 3, 4, 7 |
| 3. Contradictions of shipped names, kept in `seen.json` | `leafpeek/tables/seen.py`, `leafpeek/engine/learning.py` | 6 |
| 4. The slot under the mouse | `leafpeek/engine/learning.py` | 5 |
| 5. Documents | `docs/items.md`, `docs/game-data.md`, the two capabilities, a release note | `tcw validate` |

Tests first, in `tests/test_item_icons.py` and a new `tests/test_shared_pictures.py`. Nothing in `leafpeek/plugins/` changes.
