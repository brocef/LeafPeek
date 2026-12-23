# Round 3: part 1b, the web page

Built in the worktree `rule-page`, branch `rule-page`, commits 2ff7f177 to d8183712. With it both parts are built.

## What was done
- **`prices.py`** (2ff7f177): `checked` reads an item's records once and sorts them by price group; `piece` gives all that the page shows of one group. `item` is for every other item only. `by_stats` went. `Few` has the time of its newest price.
- **`page.py`:** the list and the search have the clean, average piece; the details open on it and another piece can be set; "Not checked"; each row's own group in "Shop open now" and "Newest listings"; the two new steps of `LINES`.
- **`main.py`:** `_page_shop` gives each row its group's prices, the reason where there is none, its slot and its place. Cosmetic pieces are priced by name.
- **Words** (355bd615): changed after reading the pictures.
- **Documents** (d8183712): design, README, plugins, compatibility, release note, capability.

## Tests
- `tools/test.py` on d8183712: 12,146 passed and 156 skipped, then 141 timing tests passed and 2 skipped; exit code 0. On the Mac only.
- `npm test`: 565 and 6 passed, types checked. `npm run build:app` changed only the record of the inputs.
- New tests are in `tests/test_market_page_groups.py`; 45 of the first 47 were seen failing before the code. 41 rules were broken once. Five of them failed no test at first; each has one now (5a097b30) and was broken again.

## Measured
Middle of 9 (40 for the click), in milliseconds, on the made-up records whose checks fit their items:

| | 1,100 visits, before | after | made-up year, before | after |
|---|---|---|---|---|
| The page after a write | 12 | 46 | 435 | 1,079 |
| The list of equipment after a write | 11 | 59 | 428 | 1,453 |
| One item in full after a write | 14 | 20 | 510 | 604 |
| A click that sets other stats | - | 9 | - | 408 |

The added time after a write is `Store.sold`, about 75 ms for each piece of equipment in the list on the year. The plan expected 0.5 s. The click's 408 ms on the year is the list built anew, which every click on the page cost before too.

## Otherwise than planned
- The tests are in a file of their own, since `tests/test_market_page.py` and `tests/test_market_groups.py` would import each other.
- `item` did not get a group: `checked` and `piece` stand beside it, so that a click reads nothing again.
- What is set in "Shop open now" is kept by the seller too, or another shop's row would open on it.
- The button is called `Back to clean, average` (`Back to the one seen last` where nobody knows the average piece): alone beside a sentence, `Clean, average` did not say what it does.
- "Enhancements left" stands in place of "slots left" under a piece's name, beside "slot 3" for its place in the shop.
- Few prices say their age from one day on. `no sold one checked` stands where one for sale was checked but none sold.
- A hovered row whose stats fit no piece says `its stats fit no such piece`.
- `Your last price` stays in the details of equipment, with `not for equipment` or `not seen in your shop`.

## Known limits
- When a place in the open shop gets its number, the row gets another id, so the browser folds it. What was set stays.
- After a new start of LeafPeek, a row still open in the browser says `Opening…` until it is folded.
- For up to 10 seconds after a hover, "Not checked" in the details can still list a row that "Shop open now" shows as checked: the open shop is written every 10 seconds.

## Not checked
- Windows, the game itself, real records with enough checks for a value, and a browser other than Chromium.
