# Implement, round 1: steps 1 to 4 of the plan

This round covers **steps 1 to 4** and the documents that belong to them. Steps 5 and 6 are not begun: step 5 waits for `row-values`. The old page
(`web/index.html`) is still there and still works, below the new parts.

Branch `market-page`, worktree `.claude/worktrees/market-page`.

## What was done

**Before anything changed:** `tests/data/market-drawings.json` keeps what the Market Analyzer sent at commit 3ade973a (shapes and panel) in 17 drawings: no shop,
the own shop, another's shop with each setting, a covered seller, the problems, and the verdict on a hovered item. A test compares each with today's (criterion 2).

**Step 1, `web_panel` in the host and the kit.**
- `@plugin.web_panel` is asked after `draw`, with the same state. An error in it shows there alone; an id in both panels is such an error, and the panel keeps its own.
- The host checks it as `panel`, with places such as "web panel 3, table, row 2". Limits, icons and hidden folders cover both.
- The view holds a list, or `null`. The overlay does not read it at all, since it would do so at every view.

**Step 2, the web library.** A plugin's page draws `web_panel ?? panel`; the Overview draws `panel`. The built app is in a commit of its own.

**Step 3, the store.** `Store.items`, `last_seen`, `listing_count`, an `offset` for `listings`; `prices.days` and `prices.lowest_now`. `prices.item` is unchanged.

**Step 4, the page.** `page.py`: the search, the pairs, "Items recorded", "Newest listings", and an item in full under its row or by a search. `main.py` makes it and gives it the
panel's problems, which both now take from `Analyzer.problems`.

## Tests

The tests of steps 1 to 3 were run and seen failing before the code; those of the page could not even be loaded before `page.py` was there, and a few were
added after it. So 28 rules were broken one at a time in the host, the kit, the web library and the page, and a test noticed each in the end. Two
were missed at first (a wrong price, and a wrong time, passed on), because the line in place of a failed section hid them; tests were added.

Run on the finished code:

- Python, the host, host process, UI parts, web panel, Market Analyzer, kit, web page, built app, hiding, item icons and overlay files: 2,193 passed; their timing tests, in one process: 95 passed.
- `npm test`: 517 and 6 passed. `npm run check:next`, `check-rules` and `tcw validate`: no faults.
- The full suite was not run, nor anything on Windows.

## Criteria

| | |
|---|---|
| 2, 3, 4, 5, 8, 10, 11 | tested (10 with the four parts there are now) |
| 9 | tested without the open shop: at most 15,633 of 20,000 letters, 502 of 1,500 entries |
| 7 | in part: an open item, the searched words and the page chosen stay over another drawing, in Python; an open row and typed text stay over another view, in the library |
| 12 | in part: at 700 pixels the page does not scroll sideways, measured in headless Chromium. The Deal column comes with step 5 |
| 1, 6 | step 5 |

## Size and time of a drawing

| Records | Drawing | Building | Host's check |
|---|---|---|---|
| a copy of the Mac's, 63 visits | 12 KB; 16 KB with two items open | 5 ms; 6 ms | 0.3 ms |
| made up, 3,001 visits in a week | 14 KB; 40 KB with two open | 48 ms; 58 ms | 0.8 ms at most |

A drawing with nothing changed costs 0.01 ms to build and about 1 ms to write out. In the browser a click showed its item after 147 ms, and a search after 76 ms.

## What the plan or the spec got wrong, or left out

- **One bad record could cost the whole list.** The spec builds sections apart. A price below 0 in one row made the median fail, and the list of every item was gone. So each item in full, and
  each item's figures in the list, are built apart too.
- **A failed section is tried again after 5 seconds,** not a minute: a locked database is soon free.
- **A search now looks in every category.** In the trial it kept the category chosen before, so it could say that nothing has a name that is recorded.
- **An error's own words are not logged,** only its kind and place, since they could hold a player's name.
- **A name recorded with two IDs** asks for its icon by its name, since neither ID is certain.
- **Two lines of the panel are no longer on the page:** the verdict on a hovered item in words, and "Can't price …: its stats were not read". The spec's table of what is lost does not name
  them. The game still shows the verdict.

## For step 5

- `Page.parts` has four parts. "Shop open now" goes in third, before "Items recorded", through `_section` with a key that holds the open shop's rows, the seller and the days looked back.
- `_row` gives a row that opens; `deal`, `money`, `named` and `_stock` make the cells; `_keys()` gives ids. `deal(…, plain=True)` is for the player's own shop.
- About 4,300 letters are left at the worst. The test of the longest texts holds the page under 16,000 now, so raise that with the shop in it.
- Two tests count four parts, and `test_host.py` says that the Market Analyzer has a page of its own.
- The documents say nothing yet of the open shop on the page, nor that the Market Analyzer brings no HTML.

## Records changed

`plugins/market-analyzer`, `apps/displays` and `tools/plugins-web-page`, as `capabilities.yaml` says. The first is to be changed again in step 5. No taxonomy term.
