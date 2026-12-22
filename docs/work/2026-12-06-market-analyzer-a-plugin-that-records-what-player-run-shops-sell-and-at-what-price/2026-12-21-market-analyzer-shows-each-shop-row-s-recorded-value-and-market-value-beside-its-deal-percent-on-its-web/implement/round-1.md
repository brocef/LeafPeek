# Implement, round 1

Branch `row-values`, worktree `.claude/worktrees/row-values`. It answers no rejection.

## What was done

First the spec and plan were corrected by the review's decisions (the comment of 2026-12-22T02:34:11Z). Then, one commit a step:

1. `prices.brief`: how a price is written beside a row.
2. `prices.value_words`: the words of the two values, the fullest first.
3. `main.wide`: counted widths that hold what the overlay draws. The own price no longer covers the percent.
4. `_beside_row`: one function places a row's labels.
5. The two values on the game, and the own price on a second line. Equipment shows its recorded value and `market ?`.
6. The setting `show_values`.
7. No values or own price on an open description, or on the verdict below it.
8. The open shop in the page's data (`_page_shop`), and the corrected description of `lookback_days`.
9. "This shop" on the page.
10. README, `docs/plugins.md`, `docs/design.md`, a release note, and the capability's description and gaps.

`visits.py`, `leafpeek/platform/` and the dependencies are unchanged.

## Test results

- The six Market Analyzer files, `test_overlay.py`, `test_built_app.py`, and the settings and price tests: 621 passed. One timing test was left out, as in every run with workers. The full suite was not run.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- Most new tests were seen failing first. Four checks passed at once or guard something already so:
  - the table of step 4 and the count of step 8 were seen failing with the behaviour broken once;
  - the rows that show no values, and the area's edges, were not broken on purpose.

## What the plan or spec got wrong

- **The margin for words.** 0.9, which the review suggested, is half a pixel short of `market 888M` at text size 0.6. It is 1.0.
- **The height of a description.** The plan took it from `place`. For an item that is no equipment, `place` covers its name alone (14 rows), while the box goes on for 102 to 165. The line naming a piece's maker is not read either. What is not read is now taken at its largest, as measured on 28 recorded descriptions, so a value a little beside a box can be left out too.
- **The verdict's lines** were not thought of. With values beside equipment they would have lain under or over them. The values now keep clear of them, and the verdict is drawn as before.
- **One line at text size 1.** Where a description covers the second line only, the own price can stand on the one line, after the values, if it fits there.
- **"At 2.5 only the percent"** holds where there is a percent. Without one, short words such as `1.20M, market ?` still fit.

## Looked at, and not

- The labels of a made shop at text sizes 1, 1.5 and 2.5 were drawn with the Mac's overlay and looked at: nothing overlaps.
- The page's script was run in jsdom with each kind of row, the own shop, no shop, and an unread seller. The words, colours and columns are right.
- **Not done:** the page was not seen in a browser, since the dedicated Claude browser was not connected. Nothing was tried on the running game or on Windows.

## Records changed

`leafpeek.capabilities/plugins/market-analyzer`, as `capabilities.yaml` says. No taxonomy term.
