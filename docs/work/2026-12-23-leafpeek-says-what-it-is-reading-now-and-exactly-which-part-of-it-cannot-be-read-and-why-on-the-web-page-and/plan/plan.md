# Plan: LeafPeek says what it is reading now, and which part cannot be read and why

`MA` stands for `leafpeek/plugins/market_analyzer`. The spec's sections and criteria are meant by their numbers.

## Parts

Step 1 is whole by itself and can go online alone. Steps 2 to 4 are one after another, and smaller since the review of 2026-12-23 (spec, section 3). The orchestrator can make each a child item.

| Step | What a player gets | Depends on |
|---|---|---|
| 1 | The owner's example: the item under the mouse, on page and overlay | nothing |
| The two mends (items of their own, later) | More hovers count | step 1, since all change `MA/hovers.py`; the conditions in the spec, section 1 |
| 2 | Nothing yet: readers can name the part that fails | nothing |
| 3 | Case 5 names the line, case 6 the hand; the Debugger's lines | 1, 2 |
| 4 | One line of the host for each panel, on page and overlay | 3 |

## Step 1: the item under the mouse, in the Market Analyzer

No change of the engine, the messages or the web library: the plugin has all it needs in `equipment_numbers`, `descriptions` and `MA/hovers.py`.

1. **`MA/hovers.py`:** beside what it decides, `Places` says of the description in the last picture `why` (a reason of the spec's section 2, or None), `found` (the row it belongs to) and `sure` (whether two pictures say so). Which rows are tied does not change.
   - `Sight` gets the box's place, left out of comparisons, to tell a mouse that moved from a hand that was found in one picture only.
2. **`MA/under_mouse.py` (new):** `UnderMouse` keeps what is shown, by the rules "When a line comes and goes", and makes the page's lines and the overlay's from one table of words. The stats are written as in "Shop open now". It takes the place of the planned `leafpeek/helpers/steady.py`: with no wait of a second there is nothing left that another plugin could use.
3. **`MA/main.py`:** `_check` tells `UnderMouse` of each new picture, after the checks were made, and asks the row's own state for `kept`. `_shop` draws the overlay's line in place of `_hint`, in the group `checks`. `HINTS` and `_hint` go.
   - "Can't price …: its stats were not read" goes too. "Its description was not read in full" stays: it says why there is no verdict, and the hover itself can be kept.
4. **`MA/page.py`:** `parts` takes the lines and puts the section above "Shop open now". It counts toward the page's limits (`LINES`).
5. **`tools/count_hovers.py` (new):** how often each reason is given, from a folder of a browser's pictures. It prints counts and codes only, and never a seller, a title or a character's name.

**Tests:** `tests/test_market_under_mouse.py` (new) for criteria 1 to 6; `tests/test_market_checks.py`, `tests/test_market_page.py` and others where they name the old hints or a section's place; `tests/test_count_hovers.py` (new) with made-up shops.

**Done when:** those pass, and every table of the database made from the 495 pictures is the same before and after (criterion 7).

## The two mends (items of their own, not built here)

The conditions and the first test are in the spec, section 1. For their requests:

- They change `MA/hovers.py`, its opening text, and `docs/design.md`, "Checks of equipment".
- `test_a_row_read_only_before_the_hover_makes_no_check` and `test_two_pictures_that_differ_make_no_check` then ask for something else.
- The 12 more checks that were counted came from the first wording. Under the conditions there will be fewer.

Two more, small ones: learn the "%" of "Knockback Chance", and find why "Storage Room 5-slot Coupon" reads in two halves only.

## Step 2: readers name the part that fails

1. **`leafpeek/extend.py`:** `Unread`, `Reading.unread` (left out of comparisons), and `Extension.reasons`, the parts, codes and fact words that it declares. A test, or the loading of the extension, finds what is not declared; nothing raises inside a reader (criterion 8).
2. **`leafpeek/builtin/descriptions.py`:** `_name`, `_requirement`, `_jobs` and `_line` hand on why they gave up. `locate` tells `no_dot` from `covered` (criterion 9). Whether the hand is on the name is asked only after the name failed, and kept with the name's ink (`leafpeek.engine.kept`).
   A browser's picture at the interface's normal size gets `normal_size`.
3. **`leafpeek/builtin/player_shop.py`:** an unread row says `covered` where the reader knows it already.
4. **`tools/measure_reasons.py` (new):** the measurement of section 5, on the desktop.

**Tests:** `tests/test_unread.py` (new); `tests/test_descriptions.py` and `tests/test_descriptions_browser.py`, one case for each code; `tests/test_reading_privacy.py` sorts every code and fact.

**Done when:** those pass, every reading of the 495 pictures is the same as before, and the limits hold on the desktop and through `tools/browser_reading` (criterion 13).

## Step 3: reasons reach plugins

1. **`leafpeek/engine/loop.py`:** `Looked.unread`, filled before the game state drops the reasons, with places in the picture's pixels. A panel that was not looked for keeps what it had.
2. **`leafpeek/host/plugins.py`:** the key `unread` in the state message. **`leafpeek/plugin.py`:** `State.unread`, empty from an older host.
3. **`MA/under_mouse.py`:** cases 5 and 6 name the line and the hand.
4. **`leafpeek/plugins/debugger/main.py`:** outlines and lines from `State.unread`, each picture as it is, in the group of their reader.

**Tests:** `tests/test_unread_messages.py` (new) for criterion 10 with stored messages of f601c64c; `tests/test_reading_privacy.py` for 14; `tests/test_debugger.py` for 12, with the committed cut pictures of descriptions and made-up covers.

**Done when:** those pass and the drawings of the cases 5 and 6 are the spec's.

## Step 4: one line of the host for each panel

Built on 2026-12-24 with some differences: each sentence by itself, `explains` in `plugin.yaml`, and the card beside the status bar (`implement/round-9.md`).

1. **`leafpeek/host/now.py` (new):** makes one line for each panel from the unread parts, with the words of `leafpeek/reasons.yaml` (new; `pyproject.toml` lists it among the package's files). `Host.view` gives them as `now`.
2. **`web/library/src/read/view.ts`, `web/library/src/read/types.ts`:** read `now`, empty when it is missing. **`web/library/src/pages/Now.tsx` (new)** draws it, and `App.tsx` places it under the state of the connection.
3. **`leafpeek/host/screen.py`, `leafpeek/host/overlay_layout.py`:** one line under the dock, neutral, and not among the notices.
4. `npm run build:app` at the root, and `npm run library` in `official-web-app/`; what they write is committed.

**Tests:** `tests/test_now.py` (new); `tests/test_overlay_layout.py`; `web/library/test/view.test.ts` and `web/library/test/pages/now.test.tsx` (new); `npm test` at the root and in `official-web-app/`, and there `npm run test:full`.

**Done when:** criteria 10 and 11 hold from the reader to the page and the overlay.

## Documentation Sync

One block at the end of each step that goes into `main`.

| Document | Step | What |
|---|---|---|
| `docs/plugins.md` [Public-Plugin-API] | 1, 3 | The Market Analyzer's section; `State.unread` |
| `docs/displays.md` [Public-Display-API] | 4 | The view's `now` |
| `docs/design.md` [Design-Decision] | 1, 2, 3 | "Checks of equipment"; the readers' interface; how reasons travel, and a line in the review history |
| `docs/compatibility.md` [Compatibility] | 2 | Descriptions from a browser at normal size are refused, and now say so; names on two lines |
| `docs/recordings.md` [Recordings] | with the task's results | the task file is deleted |
| `README.md` | 1 | The Market Analyzer's line, if it lists what the page shows |
| `examples/web_page.py` [Public-Display-API] | 4 | Shows `now` |
| `docs/release-notes/upcoming/<item>.md` [User-Visible] | 1, 3, 4 | One file, added to with each step |
| `docs/capabilities/`, `docs/taxonomy/` | 1, 4 | As `capabilities.yaml` says |

Not fired: `CONTRIBUTING.md`, `AGENTS.md`, `docs/game-data.md`, `docs/items.md`.

## Verification that tests cannot do

- **The owner's evening:** `tasks/shop-hovers-browser-windows.yaml`. Run `tools/count_hovers.py` on Chrome's pictures of those minutes, and compare the shares with the ones in `implement/round-1.md`. If another cause leads, its words and its mend come first.
- **The words themselves:** the owner reads the six cases in play (the QA plan in the spec).
- **On Windows:** the overlay's line beside a real shop, after steps 1, 3 and 4.
- **`leafpeek/platform/` and the dependencies do not change.** Nothing under `web/library/src/share/` does either.
