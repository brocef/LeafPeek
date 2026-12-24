# Plan: LeafPeek says what it is reading now, and which part cannot be read and why

`MA` stands for `leafpeek/plugins/market_analyzer`. The spec's sections and criteria are meant by their numbers.

## Parts

Step 1 is whole by itself and can go online alone. Steps 2 to 6 are one after another. The orchestrator can make each a child item.

| Step | What a player gets | Depends on |
|---|---|---|
| 1 | The owner's example: the item under the mouse, on page and overlay | nothing |
| Mend (an item of its own) | More hovers count | step 1, since both change `MA/hovers.py`; the owner's question 1 |
| 2 | Nothing yet: readers can name the part that fails | nothing |
| 3 | Case 5 names the line, case 6 the hand; other plugins can do the same | 1, 2 |
| 4 | The line for every panel, on page and overlay | 3 |
| 5 | The Debugger's lines | 3 |
| 6 | The Progression Tracker's words from the same file | 4 |

## Step 1: the item under the mouse, in the Market Analyzer

No change of the engine, the messages or the web library: the plugin has all it needs in `equipment_numbers`, `descriptions` and `MA/hovers.py`.

1. **`MA/hovers.py`:** `Places.why` gets a value for each picture with a description over the list: `kept`, `row_covered`, `page_unknown`, `row_unsure`, `edge`, `mouse_moved`, `stats_unread`, or None. `EDGE`, `NOT_CERTAIN` and `WAITING` are replaced by these. Which rows are tied does not change.
   - `mouse_moved`: the same numbers as in the picture before, at another point, and no tie.
   - `page_unknown`: as `row_covered`, while `Hover.where` is None.
2. **`leafpeek/helpers/steady.py` (new),** `Steady`: takes a reason, whether the picture is a new one, and its time, and gives the reason to show (spec, section 2). It knows nothing of shops.
3. **`MA/under_mouse.py` (new):** makes the page's section and the overlay's row from the description, the reason and one table of words. The stats are written by `page.stats_words`.
4. **`MA/main.py`:** `rows` draws the overlay's row in place of `_hint`, in the group `checks`. `web_panel` gives the section to `Page.parts`. `HINTS`, `_hint` and `_unread_stats` go.
5. **`MA/page.py`:** `parts` takes the section and puts it above "Shop open now". It counts toward the page's limits (`LINES`).
6. **`tools/count_hovers.py` (new):** the count of the spec's table, from a folder of a browser's pictures. It prints items and numbers only, and never a seller, a title or a character's name.

**Tests:** `tests/test_market_under_mouse.py` (new) for criteria 1, 4 and 5; `tests/test_steady.py` (new) for 2 and 3; `tests/test_market_checks.py` and `tests/test_market_page.py` where they name the old hints; `tests/test_count_hovers.py` (new) with made-up shops.

**Done when:** those pass; `tools/count_hovers.py` gives criterion 7; and the table `checks` made from the 495 pictures is the same before and after (criterion 6).

## The mend (its own item, not built here)

For its request:

- A remembered row counts when the page is known, at least one other row reads now, and no row reads otherwise than remembered. Two pictures count when both give the same one row and the same numbers.
- It changes `MA/hovers.py`, its opening text, and `docs/design.md`, "Checks of equipment". `test_a_row_read_only_before_the_hover_makes_no_check` and `test_two_pictures_that_differ_make_no_check` then ask for something else.
- **First measure wrong ties** for the second rule, which was not done here: made-up shops with alike rows beside each other, at all heights of the mouse, and a description that comes one picture late.
- Expected on the 495 pictures, each seen twice: 39 checks become about 51 by the first rule.

Two more, small ones: learn the "%" of "Knockback Chance", and find why "Storage Room 5-slot Coupon" reads in two halves only.

## Step 2: readers name the part that fails

1. **`leafpeek/extend.py`:** `Unread`, `Reading.unread` (left out of comparisons), and `Extension.reasons`, the parts, codes and fact words that it declares. `Unread` raises for anything else (criterion 8).
2. **`leafpeek/builtin/descriptions.py`:** `_name`, `_requirement`, `_jobs` and `_line` hand on why they gave up. `locate` tells `no_dot` from `covered` (criterion 9). Whether the hand is on the name is asked only after the name failed, and kept with the name's ink (`leafpeek.engine.kept`).
   A browser's picture at the interface's normal size gets `normal_size`.
3. **`leafpeek/builtin/player_shop.py`:** an unread row says `covered` where the reader knows it already.
4. **`tools/measure_reasons.py` (new):** the measurement of section 5, on the desktop.

**Tests:** `tests/test_unread.py` (new); `tests/test_descriptions.py` and `tests/test_descriptions_browser.py`, one case for each code; `tests/test_reading_privacy.py` sorts every code and fact.

**Done when:** those pass, every reading of the 495 pictures is the same as before, and the limits hold on the desktop and through `tools/browser_reading` (criterion 13).

## Step 3: reasons reach plugins, and plugins tell theirs

1. **`leafpeek/engine/loop.py`:** `Looked.unread`, filled before the game state drops the reasons, with places in the picture's pixels. A panel that was not looked for keeps what it had.
2. **`leafpeek/host/plugins.py`, `leafpeek/host/host.py`:** the key `unread` in the state message; the key `now` of a drawing, checked as the rest of it is.
3. **`leafpeek/plugin.py`:** `State.unread`, empty from an older host; `Plugin.now`.
4. **`leafpeek/reasons.yaml` (new)** with the words; `pyproject.toml` lists it among the package's files (no new dependency). `plugin.yaml` may have `reasons`, read in `leafpeek/host/plugins.py`.
5. **`MA/plugin.yaml`, `MA/under_mouse.py`:** its words move there, and cases 5 and 6 name the line and the hand.

**Tests:** `tests/test_unread_messages.py` (new) for criteria 8 and 11, and for 10 with stored messages of f601c64c; `tests/test_reading_privacy.py` for 14.

**Done when:** those pass and the drawings of the cases 5 and 6 are the spec's.

## Step 4: one line for every panel

1. **`leafpeek/host/now.py` (new):** joins what readers and plugins tell, one for each subject, applies `Steady`, makes the words. `Host.view` gives them as `now`.
2. **`web/library/src/read/view.ts`, `web/library/src/read/types.ts`:** read `now`, empty when it is missing. **`web/library/src/pages/Now.tsx` (new)** draws it, and `App.tsx` places it under the state of the connection.
3. **`leafpeek/host/screen.py`, `leafpeek/host/overlay_layout.py`:** one line under the dock, neutral, and not among the notices.
4. `npm run build:app` at the root, and `npm run library` in `official-web-app/`; what they write is committed.

**Tests:** `tests/test_now.py` (new); `tests/test_overlay_layout.py`; `web/library/test/view.test.ts` and `web/library/test/pages/now.test.tsx` (new); `npm test` at the root and in `official-web-app/`, and there `npm run test:full`.

**Done when:** criteria 10 and 11 hold from the reader to the page and the overlay.

## Step 5: the Debugger

**`leafpeek/plugins/debugger/main.py`:** outlines and lines from `State.unread`, without `Steady`, in the group of their reader; the Market Analyzer's rule for the hover from `MA/hovers.py`, sent in the plugin's `now`.

**Tests:** `tests/test_debugger.py`, criterion 12 with the committed cut pictures of descriptions and made-up covers.

## Step 6: the Progression Tracker

**`leafpeek/plugins/progression_tracker/main.py` and its `plugin.yaml`:** its words for a level that is not read come from `reasons`. The panel says the same as before, letter for letter. **Tests:** those it has.

## Documentation Sync

One block at the end of each step that goes into `main`.

| Document | Step | What |
|---|---|---|
| `docs/plugins.md` [Public-Plugin-API] | 1, 3 | The Market Analyzer's section; `State.unread`, `Plugin.now`, `reasons` in `plugin.yaml` |
| `docs/displays.md` [Public-Display-API] | 4 | The view's `now` |
| `docs/design.md` [Design-Decision] | 1, 2, 3 | "Checks of equipment"; the readers' interface; how reasons travel, and a line in the review history |
| `docs/compatibility.md` [Compatibility] | 2 | Descriptions from a browser at normal size are refused, and now say so; names on two lines |
| `docs/recordings.md` [Recordings] | with the task's results | the task file is deleted |
| `README.md` | 1 | The Market Analyzer's line, if it lists what the page shows |
| `examples/web_page.py` [Public-Display-API] | 4 | Shows `now` |
| `docs/release-notes/upcoming/<item>.md` [User-Visible] | 1, 3, 4, 5 | One file, added to with each step |
| `docs/capabilities/`, `docs/taxonomy/` | 1, 4 | As `capabilities.yaml` says |

Not fired: `CONTRIBUTING.md`, `AGENTS.md`, `docs/game-data.md`, `docs/items.md`.

## Verification that tests cannot do

- **The owner's evening:** `tasks/shop-hovers-browser-windows.yaml`. Run `tools/count_hovers.py` on Chrome's pictures of those minutes, and compare the shares with the spec's table. If another cause leads, its words and its mend come first.
- **The words themselves:** the owner reads the six cases in play (the QA plan in the spec).
- **On Windows:** the overlay's line beside a real shop, after steps 1, 4 and 5.
- **`leafpeek/platform/` and the dependencies do not change.** Nothing under `web/library/src/share/` does either.
