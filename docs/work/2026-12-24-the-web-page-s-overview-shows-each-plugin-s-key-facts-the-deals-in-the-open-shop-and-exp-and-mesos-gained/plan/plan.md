# Plan: the Overview's cards show each plugin's key facts

Four steps, each a commit after which the tests pass. Each new test is seen failing first. Everything new is made of invented shops, sellers and numbers.

## Step 1: a plugin gives its own card, from the kit to the page

No plugin gives one yet, so nothing changes for a player but the place of a turned-off plugin's card.

**The kit and the host**

- **`leafpeek/plugin.py`:** the decorator `Plugin.overview(function)`, beside `web_panel`. `drawing` asks it last, with an `_Errors` of its own. Its message key is `overview`.
- **`leafpeek/ui_parts.py`:** `with_card(actions, parts)` gives the actions of the panels and the card together. An id that both have must be of the same kind and call an equal function, else ValueError. A `Chips` makes its
  functions anew at each drawing, so its ids cannot be shared; the guide says so.
- **`leafpeek/host/plugins.py`:** `Drawing.overview`, a last field that is None where none was sent: checked with `check_panel(…, count, "overview")`, in `items`, in `to_json`, and with its folders hidden in `_check_once`.
- **`leafpeek/host/ui_parts.py`:** `read` gives `overview` as it gives `web_panel`.
- **`leafpeek/host/screen.py`:** `_shown` leaves it out like `web_panel`.

**The page**

- **`web/library/src/read/types.ts`, `read.ts`, `view.ts`:** `overview: ReadPart[] | null`.
- **`web/library/src/pages/Overview.tsx`:** a card draws `plugin.overview`, else `preview(plugin.excerpt)`. The parts of a plugin's own card have the class `lp-overview`. Every plugin's card has `lp-plugin-card`, and one
  whose setting `started` is off has `lp-plugin-off`.
- **`web/library/src/styles.css`:** the rules of the sketch: two columns of tiles, every other part over both, a least height of `calc(var(--s8) * 9)`, the whole width under 1,200 pixels, and `order: 1` for a turned-off plugin.
- **`leafpeek/host/web/app/`:** written by `npm run build:app`, behind the lock for heavy runs.

**Tests**

- **`tests/test_overview_parts.py`** (new, after `tests/test_web_panel.py`): criteria 2 to 5, and a message without `overview` when there is no such function.
- **`tests/ui_parts/display.json`, `valid.json`, `refused.json`:** cases for `overview` like the six for `web_panel`. Their readers `tests/test_ui_parts_display.py`, `tests/test_ui_parts_host.py` and
  `web/library/test/read.test.ts` take a missing `overview` as null.
- **Changed for the new key:** `tests/test_host.py`, `tests/test_plugins.py`, `web/library/test/view.test.ts`.
- **`web/library/test/pages/overview.test.tsx`:** criterion 1, a click on a card's button, and the classes that criterion 16 needs, also for a plugin that stopped with a problem.

## Step 2: the Progression Tracker's card

- **`leafpeek/plugins/progression_tracker/main.py`:**
  - `rows` keeps what it found out for the card: the line about the level, the request to show the inventory, and the two rates.
  - `Tracker.overview` makes the six parts from that and from the session, and calls neither `_asks` nor `_level_unread`.
  - The buttons, the time to the next level and the count of items come from functions that both use.
  - The shorter request stands beside `ASKS`, and takes its tabs from `TABS`.
- **`tests/test_progression_overview.py`** (new): criteria 10 to 13. For criterion 12 one played session runs twice, with and without the card, and the rows and the two files are compared.

## Step 3: the Market Analyzer's card

- **`leafpeek/plugins/market_analyzer/page.py`:**
  - The deal's cell, and the violet name and price, move out of `shop_section` into functions that the card uses too.
  - `Page.card(shop, problems, good, bad)` makes the three parts. It is kept by `_section`, so an error is told as for the page's sections, without a player's name.
  - `MOST_LETTERS` and `MOST_ENTRIES` go down by 800 and 40.
- **`leafpeek/plugins/market_analyzer/main.py`:** `Analyzer.overview(settings)` gives it the open shop of the last drawing (`_page`) and the panel's problems.
- **`tests/test_market_overview.py`** (new): criteria 6 to 8, over the pictures that `tests/test_market_remembered.py` and `tests/test_market_unread_seller.py` play.
- **`tests/test_market_page_groups.py`:** criterion 9. The case "two open" is within 300 letters of today's limit, so it will show fewer lines of its longest names; the ordinary page must keep all of its lines.
- **`tests/test_same_drawings.py`:** both cards are in the drawings that it compares.

## Step 4: the look in a browser, and the documents

- **`tests/data/overview-cards.json`** (new): both cards in every state of the sketch. `python tests/test_overview_cards.py` writes it.
- **`tests/test_overview_cards.py`** (new): the kept drawings are today's.
- **`tests/test_overview_in_browser.py`** (new): criteria 14 to 16.
  - LeafPeek's own page server gives out the built page, with a stand-in for the host whose view holds one kept state after the other.
  - A page of the test's own holds the built page in three frames, 1,280, 1,000 and 700 pixels wide, and posts the places that it measures.
  - It waits for each state's words in the frame, with a time limit that fails. Without a Chromium it is skipped, as the other tests in a browser are.
- **`leafpeek/host/web/app/`:** built again if the look needed a change.
- **The documents** below.

## Documentation Sync

| Document | Fires | What |
|---|---|---|
| `README.md` [Public-API] | yes | What a card on the Overview shows, and a sentence each for the two plugins |
| `docs/plugins.md` [Public-Plugin-API] | yes | A section on `plugin.overview` after "Parts for web pages alone": who draws it, ids in two places, the limits, errors, and the same parts each time. The protocol's `overview`. The two sentences that say the Overview draws the panel |
| `docs/displays.md` [Public-Display-API] | yes | `overview` in the view, how to read it, and in the list of texts that hide folders |
| `docs/design.md` [Design-Decision] | yes | Beside "A plugin can send parts for web pages alone": the third list, the ways turned down, all rows in the shop's order, and why the page gives up room |
| `docs/release-notes/upcoming/<item>.md` [User-Visible] | yes | For players, and `plugin.overview` for plugin authors |
| `docs/capabilities/`, `docs/taxonomy/web-app` | yes | As `capabilities.yaml` says |
| `examples/web_page.py` [Public-Display-API] | no | It draws `panel`, which stays. Run it once |
| `docs/compatibility.md` [Compatibility] | no | Nothing that is read changes |
| The other entries | no | No command, no name of the engine, no table, no rule for contributors or agents |

## Verification

What the tests cannot tell:

- **The look:** the filled page of made-up shops, run through a real host with a session, pictured at 1,280, 1,000 and 700 pixels, and compared with the sketch.
- **The official web app:** `npm run library`, then `npm test` and `npm run test:full` in its folder. Nothing in it changes.
- **The reader in the browser:** `tests/test_reader_in_browser.py` ran and was not skipped, since two plugins changed.
- **Time:** the drawing of the fullest page before and after, and the card's own share. More than 1 ms more for a drawing is looked into.
- **Windows:** the changed tests also run on the Windows PC before the merge.
