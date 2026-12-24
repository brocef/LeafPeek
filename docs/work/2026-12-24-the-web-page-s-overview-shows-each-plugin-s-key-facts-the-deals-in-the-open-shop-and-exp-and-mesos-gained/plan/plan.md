# Plan: the Overview's cards show each plugin's key facts

Four steps, each a commit after which the tests pass. Each new test is seen failing first. Everything new is made of invented shops, sellers and numbers.

## Step 1: a plugin gives its own card, and the layout of the whole page

The page's order and styles are settled here, before any plugin gives a card. For a player only the line beside the heading is new, and the places of the cards of plugins that are off or have a problem.

**The kit and the host**

- **`leafpeek/plugin.py`:** the decorator `Plugin.overview(function)`, beside `web_panel`. `drawing` asks it last, with an `_Errors` of its own. Its message key is `overview`. After an error in `draw` it is not asked, and `overview` holds the
  line with that error, as `panel` does.
- **`leafpeek/ui_parts.py`:** `with_card(actions, parts)` gives the actions of the panels and the card together. An id that both have must be of the same kind and call an equal function, else ValueError. A `Chips` makes its
  functions anew at each drawing, so its ids cannot be shared; the guide says so.
- **`leafpeek/host/plugins.py`:** `Drawing.overview`, a last field that is None where none was sent: checked with `check_panel(…, count, "overview")`, in `items`, in `to_json`, and with its folders hidden in `_check_once`.
- **`leafpeek/host/ui_parts.py`:** `read` gives `overview` as it gives `web_panel`.
- **`leafpeek/host/screen.py`:** `_shown` leaves it out like `web_panel`.

**The page**

- **`web/library/src/read/types.ts`, `read.ts`, `view.ts`:** `overview: ReadPart[] | null`.
- **`web/library/src/pages/Overview.tsx`:**
  - A card draws `plugin.overview`, else `preview(plugin.excerpt)`. The parts of a plugin's own card have the class `lp-overview`.
  - The cards are put in the spec's order in the document itself. The first group is each plugin whose setting `started` is on and that has `overview`, or has a problem and gave an `overview` since the page was opened. The page remembers these names. Its cards have `lp-own-card`.
  - The heading's line: of all that `now` has with a `short`, the first with a `do`, else the first. It leaves out nothing for `told_by`.
- **`web/library/src/styles.css`:** the rules of the sketch (`new2.css`):
  - For the cards: two columns of tiles, every other part over both, a least height of `calc(var(--s8) * 9)`, and the whole width under 1,200 pixels.
  - For their tables: `table-layout: fixed`, a first column of 48%, less room at a cell's right, long words that break, and chips that do not.
  - For the heading: no wrapping, and a least height for two lines beside it.
- **`leafpeek/host/web/app/`:** written by `npm run build:app`, behind the lock for heavy runs.

**Tests**

- **`tests/test_overview_parts.py`** (new, after `tests/test_web_panel.py`): criteria 2 to 5, a card after an error in `draw`, and a message without `overview` when there is no such function.
- **`tests/ui_parts/display.json`, `valid.json`, `refused.json`:** cases for `overview` like the six for `web_panel`. Their readers `tests/test_ui_parts_display.py`, `tests/test_ui_parts_host.py` and
  `web/library/test/read.test.ts` take a missing `overview` as null.
- **Changed for the new key:** `tests/test_host.py`, `tests/test_plugins.py`, `web/library/test/view.test.ts`.
- **`web/library/test/pages/overview.test.tsx`:** criteria 1, 22 and 24, and a click on a card's button. Criterion 24 with an older host, a plugin that crashed, one that was turned off after crashes, and one that waits for its start.
- **`tests/data/overview-cards.json`** (new): both cards in every state of the sketch, here written by hand. Steps 2 and 3 put the plugins' own drawings in their place.
- **`tests/test_overview_in_browser.py`** (new): criteria 19 to 23, and 25.
  - LeafPeek's own page server gives out the built page, with a stand-in for the host. Its view has all cards, "What is read" with and without a fault, and one kept state after the other.
  - A page of the test's own holds the built page in three frames, 1,280, 1,000 and 700 pixels wide and 800 high, and posts the places that it measures: the cards, the rows, the columns, the figures and the heading's line.
  - It waits for each state's words in the frame, with a time limit that fails. Without a Chromium it is skipped, as the other tests in a browser are.
  - It runs a second time with every letter 3% further apart. On Windows a browser is always there (Edge), so a skip there is a failure.
  - Seen failing: with today's order (19), without the least height (20), without the fixed columns (21), without the room beside the heading (20), and with the panel's longer request (25).

## Step 2: the Progression Tracker's card

- **`leafpeek/plugins/progression_tracker/main.py`:**
  - `rows` keeps what it found out for the card: the line about the level, the request to show the inventory, and the two rates as `per_hour` gives them, None or a number.
  - The numbers per hour are kept for the card with their time and what they belong to: the session, whether it runs, and since when. They are made anew when that is another, or after 10 seconds.
  - The average is what was gained by `Session.length`, from `SHORTEST` seconds on.
  - `Tracker.overview` makes the six parts from that and from the session, and calls neither `_asks` nor `_level_unread`.
  - The buttons, the time to the next level and the count of items come from functions that both use.
  - The two shorter requests stand beside `ASKS` and `ASKS_AGAIN`, and take their tabs from `TABS`. The time without seconds stands beside `duration`.
- **`tests/test_progression_overview.py`** (new): criteria 11 to 18.
  - For criterion 12 a session gains, then runs 11 minutes without a gain.
  - For criterion 13 a session is kept while it runs, read by a new `Tracker`, resumed, and gains again.
  - For criterion 17 the test counts the drawings in which a number per hour changed, in every minute. Seen failing without the 10 seconds.
  - For criterion 14 one played session runs twice, with and without the card, and the rows and the two files are compared.
- **`tests/data/overview-cards.json`:** the tracker's states are now those that the test above draws. The state "kept from before" has "–" for both rates, and the averages.

## Step 3: the Market Analyzer's card

- **`leafpeek/plugins/market_analyzer/page.py`:**
  - The violet name and price move out of `shop_section` into functions that the card uses too.
  - `deal` can leave out what is no deal: `deal(…, only=True)` gives the plain percent where the threshold is not reached. The page does not use it. The thresholds come from `_thresholds`, which also settles wrong settings.
  - `Page.card(shop, problems, good, bad)` makes the three parts, with the title cut to 30 letters and the problem to 120. It is kept by `_section`, so an error is told as for the page's sections, without a player's name.
  - `MOST_LETTERS` and `MOST_ENTRIES` go down by 800 and 40.
- **`leafpeek/plugins/market_analyzer/main.py`:** `Analyzer.overview(settings)` gives it the open shop of the last drawing (`_page`) and the panel's problems.
- **`tests/test_market_overview.py`** (new): criteria 6 to 9 and 16, over the pictures that `tests/test_market_remembered.py` and `tests/test_market_unread_seller.py` play. Criterion 7 also over percents around both thresholds, against the overlay's own comparison.
- **`tests/test_market_page_groups.py`:** criterion 10. The case "two open" is within 300 letters of today's limit, so it will show fewer lines of its longest names; the ordinary page must keep all of its lines.
- **`tests/data/overview-cards.json`:** the analyzer's states are now those that its test draws.
- **`tests/test_same_drawings.py`:** both cards are in the drawings that it compares.

## Step 4: the look with the real cards, and the documents

- **`tests/test_overview_cards.py`** (new): the kept drawings are today's. `python tests/test_overview_cards.py` writes them anew.
- **The whole page** through a real host, compared with the sketch ("Verification"). What it shows is mended in the styles, and `leafpeek/host/web/app/` built again.
- **The documents** below.

## Documentation Sync

| Document | Fires | What |
|---|---|---|
| `README.md` [Public-API] | yes | The Overview's order, what a card shows, the line beside the heading, and a sentence each for the two plugins |
| `docs/plugins.md` [Public-Plugin-API] | yes | A section on `plugin.overview` after "Parts for web pages alone": who draws it, ids in two places, the limits, errors (also one in `draw`), the same parts each time, the room of 288 pixels, and tables of at most four columns, whose widths are fixed. The protocol's `overview`. The sentences that say the Overview draws the panel |
| `docs/displays.md` [Public-Display-API] | yes | `overview` in the view, how to read it, and in the list of texts that hide folders |
| `docs/design.md` [Design-Decision] | yes | Beside "A plugin can send parts for web pages alone": the third list, the ways turned down, all rows in the shop's order, why the page gives up room, and why the card marks fewer rows than the page. The page's order, and the line beside the heading. "The status bar's values are the core's" calls that card the first, which changes |
| `docs/release-notes/upcoming/<item>.md` [User-Visible] | yes | For players, and `plugin.overview` for plugin authors |
| `docs/capabilities/`, `docs/taxonomy/web-app` | yes | As `capabilities.yaml` says |
| `examples/web_page.py` [Public-Display-API] | no | It draws `panel`, which stays. Run it once |
| `docs/compatibility.md` [Compatibility] | no | Nothing that is read changes |
| The other entries | no | No command, no name of the engine, no table, no rule for contributors or agents |

## Verification

What the tests cannot tell:

- **The look:** the filled page of made-up shops, run through a real host with a session, pictured at 1,280 × 800, 1,000 × 800 and 700 × 800, and compared with the sketch's `page-…` and `states-2-…`. Once with the Debugger
  and the Development plugin on, once with a row that does not read.
- **The official web app:** `npm run library`, then `npm test` and `npm run test:full` in its folder. Nothing in it changes.
- **The reader in the browser:** `tests/test_reader_in_browser.py` ran and was not skipped, since two plugins changed.
- **Time:** the drawing of the fullest page before and after, and the card's own share. More than 1 ms more for a drawing is looked into.
- **Windows:** the changed tests also run on the Windows PC before the merge. Its font is another one, so `tests/test_overview_in_browser.py` must have run there and not been skipped.
