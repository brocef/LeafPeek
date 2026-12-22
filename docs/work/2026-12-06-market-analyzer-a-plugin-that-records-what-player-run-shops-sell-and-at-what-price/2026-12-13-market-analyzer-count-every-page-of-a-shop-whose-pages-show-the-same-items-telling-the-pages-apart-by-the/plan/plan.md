# Plan: count every page of a shop whose pages show the same items

The rule goes into a file of its own, with its tests, before anything uses it. Then the store learns to keep its result, and only then is
it given one. Sales and prices are not touched at any step. The item is not merged before `tasks/shop-scrolling.yaml` has a result.

Run each step's tests with `/Users/brian/Projects/LeafPeek/.venv/bin/pytest <file>` from the worktree. Every new test is seen failing
first; where a step adds a condition to a rule, the condition is taken out once to see its test fail.

## 1. Taking pages

- **Test first**, `tests/test_market_pages.py` (new). A helper `look(place, "aabcbc")` makes a picture from letters, a small one sold.
  - Two pictures alike take a page; one does not; a different place, a different row, an unread row or an unread place between them does not.
  - Seeing a page again keeps its first time and moves its last. A sale at a place replaces the rows and both times.
  - Another item at a place drops the other pages.
  - A sold row in stock again at its place sets `restocked`, which stays set.
  - Every place read joins `read`, also from a picture that takes no page. It stays there when the pages are dropped.
  - `reopened()` drops the pages, and the next picture is not the second of two in a row.
- **Code**, `leafpeek/plugins/market_analyzer/pages.py` (new): `Page` (rows, `since`, `until`) and
  `Pages.take(now, place, picture)`. `since` is the time of the first of the two pictures.
- `_kind` moves there from `visits.py:119` as `kind_of`, and `visits.py` imports it, so that neither file imports the other in a circle.

Done when the new tests and `tests/test_market_analyzer.py` pass.

## 2. Whether the places fit one list

- **Test first**, same file: 0/93/186 and 0/62/124/186 fit, also one pixel off. 0/62/186, 0/93, 0 alone and 19 even
  steps do not. Nor do places that fit while another place was read but is not held.
  A new place after a full fit drops the other pages (criterion 14).
- **Code**, `pages.py`: `Pages.one_list()`, and its use in `take`. `SCROLL_END` comes from `leafpeek.builtin.player_shop`.

## 3. Whether the pages share rows

- **Test first**, same file, on two pages at a time:
  - other items, a missing row, and sold before in stock speak against a scroll; in stock before sold does not;
  - the recorded pages 1-2, 2-3 and 3-4 speak against 1 to 5, 1 to 5, and 1, 3 and 5.
- Then on whole visits: the recorded shop shares no row; one pair by a sold row alone is not enough; after `restocked`, sold rows are no evidence.
- **Code**, `pages.py`: `against(upper, lower, rows, sold)` and `Pages.apart()`.

## 4. Counting

- **Test first**, same file: the pages' sum is taken per item, price and bundle when it is more than today's, else nothing is said of it; an older
  reading that the pages no longer show gets a number below zero; with no proof the result is empty.
- **Code**, `pages.py`: `Pages.more(gathered: Counter) -> dict[Row, int]`: how many more rows than `gathered` holds, never 0. `gathered`
  is not changed.

## 5. The store keeps it

- **Test first**, `tests/test_market_pages.py`, criteria 21 to 23:
  - an older database gains the table, its rows unchanged; for reading only, nothing changes on the disk and the numbers are today's;
  - the code of before the change writes into a newer database. The test runs the old `insert into listings values` with its ten values, and so fails
    should anyone add a column to `listings`;
  - `Store.listings` gives `rows` and `listed`; `counts` and the page's "Listed" follow `listed`; `previous` and every price do not;
  - a visit written again replaces its entries.
- **Code**, `leafpeek/plugins/market_analyzer/store.py`: the table `more_rows` and its index in `SCHEMA`; `write`, `counts`, `listings` and `read_only`.
  `visits.py`: `Visit` gains `pages: Pages`, after the present fields, since tests make a `Visit` by position, and the property `more`: nothing
  for a visit cut into parts, else `pages.more(rows)`. `prices.py`: one word, `r["listed"]` for `r["rows"]` in the page's "Listed".

## 6. Using it in a visit

- **Test first**, `tests/test_market_pages.py`, through `Visits.see` with a `scroll_position`: criteria 1 to 14, one test each. Criteria
  1, 2, 6, 8, 9 and the first half of 7 fail with today's code. The others guard against counting too much; each is seen failing with
  one condition of the rule taken out.
- Criterion 17 through the store. Criterion 18: a shop closed (`None` for longer than `GONE`) and seen again within `JOIN`. Criterion 19 through
  `Analyzer.step`, with `sent_again` of `tests/test_market_analyzer.py`. Criterion 15: the recorded pages shown as the own shop.
- **Code**, `leafpeek/plugins/market_analyzer/visits.py`:
  - In the branch for shops that are not `parted`: `pages.take(now, value.get("scroll_position"), picture)` after `add`. Nothing else in it changes.
  - A visit continued within `JOIN` seconds calls `pages.reopened()`.

Done when the plugin's other test files pass unchanged.

## 6b. Made-up visits, and the same sales

- Criterion 16, 2,000 visits with fixed seeds through `Visits.see`. Seen failing with the check for even steps taken out.
- Criterion 20, in the tests: pairs of visits through the analyzer and its store, once with the thumb's places and once without any, which is
  today's code. The tables `visits`, `listings` and `sales` must be the same, and some pairs must have entries in `more_rows`, or the test proves nothing.
- Criterion 20, outside the repository: the same with the plugin's code of before the change, taken from Git, on many more pairs.

## 7. The investigation script says the count

- **Test first**, `tests/test_investigate_shop_pages.py`: the recorded pages, made up, give the line
  `listed by the Market Analyzer: 24 rows (7 sold)`. No seller's name is in what is printed.
- **Code**, `tools/investigate/shop_pages.py`: after the summary, the readings go through `Visits` with the made-up seller "shop" and
  the line is printed, followed by one line for each letter with its rows in stock and sold.

## 8. Documentation Sync

- `docs/design.md` [Design-Decision]: a dated paragraph beside "One row of the player's own shop is one row", with the rule, what it
  rests on, that sales do not use it, why it has a table of its own, and the last-page risk. A dated line in section 19.
- `leafpeek/builtin/player_shop.py`, the docstring at line 42: the second recorded list, at 0, 62, 124 and 186. Text only.
- `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml`, the gap "Two equal stacks on different parts": now only where the
  pages do not prove it. Use the `tcw:capabilities-create` skill.
- `docs/release-notes/upcoming/<item folder's name>.md` [User-Visible], under `## Fixed`.
- Not fired: README, `docs/compatibility.md` (no reader's limit changes), `docs/plugins.md`, `docs/recordings.md`.

Then run `tcw validate` and `/Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek check-rules leafpeek/`.

## 9. On the Windows PC (criterion 24)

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
- `listed by the Market Analyzer: 24 rows (7 sold)`
- Right below it, these three lines:

  ```text
    A : 0 in stock, 2 sold
    B : 9 in stock, 2 sold
    C : 8 in stock, 3 sold
  ```

- The last line of the tests is `67 passed`, with the time.

**If it prints 12**, the proof was not found: send back the "stays" part of the printout, which shows the pages taken and their order.
Any other number is a defect. The printout holds no player's name.

## Verification

- The tests cannot show how the wheel and the arrows move a list. When `tasks/shop-scrolling.yaml` has a result, run the same script on
  it. Check that the last page ends with empty places, or that its first row follows the page before, and that the thumb moves in
  proportion to the rows. If not, the item goes back to spec.
- The owner's check in play is the spec's QA plan.
