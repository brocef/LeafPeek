# Plan: covered rows stay visible

The first version has two steps, which go into `main` together. Every new test is seen failing first. The later steps are named at the end.

## Step 1: the helper

- **`leafpeek/helpers/remembered.py`** (new): `RememberedShop` with `follow(state)`, `rows`, `page` and `pages`, and the frozen `RememberedRow` (`entry`, `read_at`, `covered_since`, `remembered`).
  - It has a `ShopSlots` of its own, which says when the bar shows another list. It gives it only pictures that are certain, with six places each, so that covered empty places are no change.
  - A page holds the rows that are certain, and those that wait for a row to agree. Leaving a page makes all of its rows wait.
  - The item under the mouse is the first entry of `equipment_numbers`. Only its name and place are used, and only from the same picture.
- **`leafpeek/helpers/__init__.py`**: exports both names, and `ShopSlots`, which the guide names already.
- **`tools/count_remembered.py`** (new): plays folders of pictures through the plugin, as `tools/count_hovers.py` does, and counts what the page shows of the covered rows. It prints counts only, never a name. `--apart 3` counts every third shop by itself.

**Tests:** `tests/test_remembered.py` (new) has the reviewers' shops, each point of the rule, closed, a pause and the same state twice. `tests/test_count_remembered.py` (new).

**Done when:** criteria 1 to 8 hold for the helper's rows.

## Step 2: the Market Analyzer's web page

- **`leafpeek/plugins/market_analyzer/main.py`**
  - `_shop` tells the helper of every state, first of all.
  - `_page_shop` gets its rows, their slots and how many pages there are from the helper, and each row's age in the spec's steps, so that the section is not built anew each second.
  - All else that `_shop` draws keeps `covered.remember` and `ShopSlots`, unchanged.
- **`leafpeek/plugins/market_analyzer/page.py`**: `shop_section` draws the tone and the words.
- `checks.py`, `hovers.py`, `visits.py` and `store.py` are not touched.

**Tests:** `tests/test_market_remembered.py` (new): criteria 1 and 9 to 12 through the page. No test of today has to be turned round. One shows two pictures at the same instant, and gets half a second between them.

**Done when:** criteria 9 to 13 hold.

## Documentation Sync

| Document | What |
|---|---|
| `docs/plugins.md` [Public-Plugin-API] | The helper, with an example, beside `covered` |
| `docs/design.md` [Design-Decision] | Section 8.4: the rule and its numbers. Section 7.3 names the helper. Section 12.5: the web page's covered rows |
| `docs/compatibility.md` [Compatibility] | Only if a row of it speaks of covered rows |
| `docs/release-notes/upcoming/<item>.md` [User-Visible] | For players and for plugin authors |
| `docs/capabilities/`, `docs/taxonomy/` | As `capabilities.yaml` says |
| `README.md` [Public-API] | The Market Analyzer's "Shop open now" |

Not fired: `CONTRIBUTING.md`, `AGENTS.md`, `docs/displays.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `examples/`.

## Later steps

Each needs its own look at the spec first.

1. **The Debugger** asks `RememberedShop` for a player's shop. Three of its tests say the opposite of the new rule and need a look at why.
2. **The inventory and an NPC's shop** for every plugin: `covered.remember` with the keys, comparison and shifts that the Debugger has now.
3. **The overlay's labels**, only if a count of labels before and after speaks for it.

## Verification that tests cannot do

- **The 495 pictures** are on the owner's Mac alone. Their counts go into `implement/round-1.md`.
- **In play:** the QA plan in the spec, above all whether rows that wait after a page was turned back disturb.
- `leafpeek/platform/`, the dependencies and `web/` do not change.
