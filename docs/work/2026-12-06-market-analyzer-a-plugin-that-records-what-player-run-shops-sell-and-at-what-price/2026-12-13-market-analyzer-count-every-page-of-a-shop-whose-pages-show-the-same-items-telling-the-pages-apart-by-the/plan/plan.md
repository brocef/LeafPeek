# Plan: count every page of a shop whose pages show the same items

The rule goes into a file of its own, with its tests, before anything uses it. Step 5 is the only one that changes what is recorded.
Run each step's tests with `/Users/brian/Projects/LeafPeek/.venv/bin/pytest <file>` from the worktree. Every new test is seen failing
first; where a step adds a condition to a rule, the condition is taken out once to see its test fail.

## 1. Taking pages

- **Test first**, `tests/test_market_pages.py` (new). A helper `look(place, "aabcbc")` makes a picture from letters, a small one sold.
  - Two pictures alike take a page; one does not; a different place, a different row, an unread row or an unread place between them does not.
  - Seeing a page again keeps its first time and moves its last. A sale at a place replaces the rows and both times.
  - Another item at a place drops the other pages.
  - A sold row in stock again at its place sets `restocked`, which stays set.
- **Code**, `leafpeek/plugins/market_analyzer/pages.py` (new): `Page` (rows, `since`, `until`) and
  `Pages.take(now, place, picture)`. `since` is the time of the first of the two pictures.
- `_kind` moves there from `visits.py:119` as `kind_of`, and `visits.py` imports it, so that neither file imports the other in a circle.

Done when the new tests and `tests/test_market_analyzer.py` pass.

## 2. Whether the places fit one list

- **Test first**, same file: 0/93/186 and 0/62/124/186 fit, also one pixel off. 0/62/186, 0/93, 0 alone, 19 even steps, and a page of
  five rows before the last do not. A new place after a full fit drops the other pages (criterion 14's first half).
- **Code**, `pages.py`: `Pages.one_list()`, and its use in `take`. `SCROLL_END` and `ROWS` come from `leafpeek.builtin.player_shop`.

## 3. Whether the pages share rows

- **Test first**, same file, on two pages at a time:
  - other items, a missing row, and sold before in stock speak against a scroll; in stock before sold does not;
  - the recorded pages 1-2, 2-3 and 3-4 speak against 1 to 5, 1 to 5, and 1, 3 and 5.
- Then on whole visits: the recorded shop shares no row; one pair by a sold row alone is not enough; after `restocked`, sold rows are no evidence.
- **Code**, `pages.py`: `against(upper, lower, rows, sold)` and `Pages.apart()`.

## 4. Counting

- **Test first**, same file: the pages' sum is taken per item, price and bundle when at least today's, else today's rows; the order of
  rows is that in which they were first gathered; with no proof the result equals what was given.
- **Code**, `pages.py`: `Pages.counted(gathered: Counter) -> Counter`, a new `Counter` each time.

## 5. Using it in a visit

- **Test first**, `tests/test_market_pages.py`, through `Visits.see` with `shop(...)` from `tests/test_market_analyzer.py` and a
  `scroll_position`: criteria 1 to 14, one test each. Criteria 1, 2, 6, 7, 8, 9 and the end of 14 fail with today's code. The others
  pass with it and guard against counting too much; each is seen failing with one condition of the rule taken out.
- Criterion 15: the recorded pages shown as the own shop (`Visits(parted=lambda _: True)`) give the same rows with and without
  `scroll_position`.
- **Code**, `leafpeek/plugins/market_analyzer/visits.py`:
  - `Visit` gains `most: Counter`, which `add` now fills, and `pages: Pages`. Both go after the present fields, since tests make a
    `Visit` by position.
  - In the branch for shops that are not `parted` (line 312): `add`, then `pages.take(now, value.get("scroll_position"), picture)`, then
    `visit.rows = visit.pages.counted(visit.most)`. The other branch is not touched.
  - A visit continued within `JOIN` seconds keeps its pages.
  - The module's docstring says how the rows of another player's shop are counted.

Done when `tests/test_market_analyzer.py`, `test_market_own_rows.py`, `test_market_deals.py`, `test_market_own_price.py` and
`test_market_scroll_overlay.py` pass unchanged.

## 6. Made-up visits

- **Test**, `tests/test_market_pages.py`: criterion 16, 2,000 visits with fixed seeds, through `Visits.see`. The lists have 7 to 40 rows
  that repeat every 1 to 6, moved by 1 to 6 rows, with covered rows, unread places and sales.
- It is seen failing with the check for even steps taken out. In the trial that made about one visit in four too high.

## 7. The investigation script says the count

- **Test first**, `tests/test_investigate_shop_pages.py`: the recorded pages, made up, give the line
  `counted by the Market Analyzer: 24 rows (7 sold)`. No seller's name is in what is printed.
- **Code**, `tools/investigate/shop_pages.py`: after the summary, the readings go through `Visits` with the made-up seller "shop" and
  the line is printed, followed by one line for each letter with its rows in stock and sold.

## 8. Documentation Sync

- `docs/design.md` [Design-Decision]: a dated paragraph beside "One row of the player's own shop is one row", with the rule, what it
  rests on, and the last-page risk. A dated line in section 19.
- `leafpeek/builtin/player_shop.py`, the docstring at line 42: the second recorded list, at 0, 62, 124 and 186. Text only.
- `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml`, the gap "Two equal stacks on different parts": now only where the
  pages do not prove it. Use the `tcw:capabilities-create` skill.
- `docs/release-notes/upcoming/<item folder's name>.md` [User-Visible], under `## Fixed`.
- Not fired: README, `docs/compatibility.md` (no reader's limit changes), `docs/plugins.md`, `docs/recordings.md`.

Then run `tcw validate` and `/Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek check-rules leafpeek/`.

## 9. On the Windows PC (criterion 17)

After the orchestrator has pushed the branch, the Windows session runs these in PowerShell, from the top folder of its copy of the
repository, with nothing uncommitted there:

```powershell
git fetch origin
git switch --detach origin/identical-pages
$env:PYTHONPATH = (Get-Location).Path
$data = if ($env:LEAFPEEK_DATA) { $env:LEAFPEEK_DATA } else { "$HOME\LeafPeekData" }
.venv\Scripts\python tools\investigate\shop_pages.py "$data\tasks\shop-identical-pages\shop-identical-pages-1"
.venv\Scripts\python -m pytest tests\test_market_pages.py tests\test_investigate_shop_pages.py
Remove-Item Env:PYTHONPATH
git switch -
```

**Expected:**

- `thumb places held: 0 62 124 186; steps 62 62 62; 0, 186 and even steps between: yes`
- `counted by the Market Analyzer: 24 rows (7 sold)`
- By letter: A 0 in stock and 2 sold; B 9 and 2; C 8 and 3.
- Both test files pass.

**If it prints 12**, the proof was not found: send back the "stays" part of the printout, which shows the pages taken and their order.
Any other number is a defect. The printout holds no player's name.

## Verification

- The tests cannot show how the wheel and the arrows move a list. When `tasks/shop-scrolling.yaml` has a result, run the same script on
  it. Check that the last page ends with empty places, or that its first row follows the page before, and that the thumb moves in
  proportion to the rows. If not, the item goes back to spec.
- The owner's check in play is the spec's QA plan.
