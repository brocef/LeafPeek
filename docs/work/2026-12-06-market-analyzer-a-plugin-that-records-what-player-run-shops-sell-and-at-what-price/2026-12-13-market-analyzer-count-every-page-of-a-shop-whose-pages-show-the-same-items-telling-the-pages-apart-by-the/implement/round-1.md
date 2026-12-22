# Implement round 1

Branch `identical-pages`, worktree `.claude/worktrees/identical-pages`. Built after the comment of 2026-12-22T02:57:28Z: sales stay on today's
counts, and the count by pages is used only for how many rows a shop lists. **Not to be merged before `tasks/shop-scrolling.yaml` has a
result and it is read.**

## What was done

1. **Spec and plan** brought into line with that comment (da22d72e).
2. **The rule**, `pages.py` (new): taking pages, whether they fit one list, whether they share rows, and how many more rows there are.
3. **The store**: the table `more_rows`. `Store.listings` gives `listed` beside `rows`; `Store.counts` and the page's "Listed" use it.
4. **The visit**: another player's shop gives each picture to its pages. A visit continued after the window was closed drops them.
5. **`tools/investigate/shop_pages.py`** says how many rows are listed.
6. **Documents**: design section 12 and its review history, the player-shop reader's docstring, the capability's gap, a release note.

In the files that the branch `row-values` also changes, one word changed: `r["listed"]` for `r["rows"]` in `prices.item`. `main.py`, `plugin.yaml` and
`web/index.html` are untouched. Both branches change the capability record and `docs/design.md`, in different places.

## What a player sees change

- "Listed" for an item on the Market Analyzer's page, and "listings kept" on its panel. The recorded shop adds 24 rows, not 12.
- Nothing else: no price, percent, sale, history or row of a table.

## The same sales

- **57,600 pairs of made-up visits** went through the whole plugin, once with its code of before the change (815ca21a) and once with this one. The tables
  `visits`, `listings` and `sales` were the same in every pair: 13,474 sales in each. In 7,052 pairs the pages added rows.
- The tests hold 400 such pairs, with and without the thumb's places.

The built rule was also run over 100,000 single visits of the earlier trial. It said the same as the trial's rule in every one. Too many rows:
0 of 32,000 with nothing changed or rows sold; 3 of 32,000 restocked; 18 of 16,000 with a row added or removed; 584 of 10,000 if the last page is
filled up with rows already shown, which is what the awaited recording has to rule out.

## Tests

- `pytest` on the plugin's test files, the player-shop reader's, `test_tier_icons.py`, `test_price_command.py`, `test_curly_apostrophe.py`, `test_no_fixed_sleeps.py` and
  `test_investigate_shop_pages.py`: 974 passed, 79 skipped.
- `test_market_pages.py` and `test_investigate_shop_pages.py`, new or changed here: 67 passed.
- Each condition of the rule, each part of the store's join and each use of the pages was taken out once; a test failed every time.
- `check-rules`: exit 0. `tcw validate`: 0 errors.

## What the plan or spec got wrong

- **A column of its own would have stopped every older LeafPeek.** They write listings without naming the columns, so each write would fail with
  "table listings has 11 columns but 10 values were supplied". That includes going back from this branch to main with the same data
  folder. A table of its own does what was meant, and a test holds `listings` to its ten columns.
- **The condition that every page but the last has six rows** changed nothing in 191,992 visits, and is left out. The others stay; the spec has a table of
  what each prevents.
- **The spec's QA plan** said the page shows each row as often as the shop has it. Its tables never show how many equal rows there are; the QA
  plan now uses "Listed".
- There is no `last_rows` in the plugin.
- The plan had `Visit.more` in step 6. The store's tests needed it in step 5.

## Not done

- The Windows step (plan, section 9). Its commands were checked by reading; the lines it expects were printed here from the same pages, made up.
- The full test suite, left to the orchestrator.

## Records changed

`plugins/market-analyzer`: its gap on equal stacks. No taxonomy.

## Answers

No rejection. The review's six decisions (comment of 2026-12-22T02:42:34Z): 1 is replaced by the later comment, with both its conditions kept; 2 to 6 are in the spec, the
code and the tests.
