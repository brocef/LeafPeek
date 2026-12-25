# Plan: a check is kept where one picture, a reopened shop or an unread name would lose it

`MA` stands for `leafpeek/plugins/market_analyzer`. "Criterion" and "section" are the spec's. The tests pass after each step.

Python is the main tree's, from the worktree's top folder: `/Users/brian/Projects/LeafPeek/.venv/bin/python -m pytest <files>`.

**Before step 1:** the item of the branch `checked-before` is merged, and this branch has it. It changes `MA/checks.py`, `MA/later.py` and `MA/main.py` too. The line numbers of the spec move by it, the rules do not.

The steps go from the smallest to the largest. Each can be merged by itself.

## Step 1: E, the fuller check stays

**`MA/checks.py`**

- Add `Check.differs(other) -> bool`: other stats or enhancements left, or a (+N) or gender that both read and that is not the same.
- Add `Check.covers(other) -> bool`: they do not differ, and each of (+N) and gender that the other has, this one has too.
- `_take`: `same` is every check of the same key that `covers` the new one. Nothing else in it changes.
- Remove `Check.shows` only if nothing uses it any more. `Numbers.agree` of `checked-before` does.

**`MA/later.py`**

- `changed`: the last line asks `then.check.differs(now.check)`.

**Tests**

- `tests/test_market_checks.py`: criterion 9, each line of the table, hovered in one visit and in two, for sale and sold. The second hover is two pictures with `name`, `improved` and `gender` None.
- `tests/test_market_later.py`: two visits' hovers of one piece, one without (+N), leave the rows below in their places.

**Done when** `tests/test_market_*.py` pass, with no old test changed.

## Step 2: C, a shop opened again

**`MA/checks.py`**

- Add `Checks.reopened()`. It sets `_page` to None, so that the next reading of the bar undoes nothing.
- It does nothing where another page seen agrees with the page of `_page` in every row that both have in `_seen` (the item, price and bundle).

**`MA/visits.py`**

- `Visits.see`: call `reopened()` where a visit is taken out of `ended` and goes on. Not for the own shop's visit cut into parts, whose checks go on by `Checks.copy`.

**Tests, `tests/test_market_checks.py`**

- Criterion 8, in shops of two and three pages, after 20 seconds, 2 minutes and a day, with the same answer each time.
- With both pages alike in every row the row asks, as today.
- `test_a_page_turned_while_the_bar_was_hidden_leaves_no_check_in_the_wrong_slot` passes unchanged: that shop was not closed.

**Done when** `tests/test_market_*.py` pass, with no old test changed.

## Step 3: the measurement as a test, before the largest rule

**`tests/market_shops.py`** (new, a helper)

- Random made-up shops from a seed, as a list of pictures: the time, the rows and the bar as read, the hover, and beside them the rows and the bar as they truly were.
- The events of the spec's section 5: sales, removals, pieces put up, prices changed, swaps for alike pieces, one-picture misreadings, a bar of another page, hovers with the bar hidden, and a shop opened again. No page is turned unseen in them: those give wrong checks of their own, today too.
- Each piece has stats of its own, so that a check says whose it is.
- `play(pictures, true=False)` gives each row's check at the end of each visit.

**`tests/test_market_random_shops.py`** (new)

- Criterion 11: the wrong checks of a play are among those of the play in which every picture read right, for 150 shops with alike rows rare and 150 with alike rows common.
- With the faults A and B left out of the shops it passes before step 4. Step 4 switches them on.
- Time: 300 shops played twice take about 40 seconds in one process. Split them into 10 tests by seed, so that the parallel run shares them.

**Done when** the new file passes with steps 1 and 2 in place.

## Step 4: A and B, the doubtful picture

This is the riskiest step. Section 1 of the spec is its contract.

**`MA/checks.py`**

- `SOON = 2.0`, the seconds in which a picture can be contradicted.
- `Doubt`, a small dataclass: what `Checks` knew before the picture (`was`), and of the picture its page, rows, slots, `whole`, pages and time; the slots `changed` and `fresh`; and whether the page is `another` or `new_with_old_rows`.
- `Checks._doubt: Doubt | None`.
- `_known() -> dict[str, Any]` copies every field but those in `NOT_TAKEN_BACK`: `earlier`, `earlier_of`, `guess` and `_doubt`. Lists, sets and dictionaries are copied, and the sets inside `_maybe` too. `_undo` puts them back and sets `asked` to None, so that `later.follow` works all out anew.
- `see`, at its very beginning, and with the bar read but for what is said below:
  1. `_contradicted(rows, page, now, number)` judges the doubt there is, by the table of the spec's section 1. With the bar hidden, it only strikes out slots that read alike a second time.
  2. `_new_here(rows, page)` decides whether this picture is doubtful, by the four cases. If so, keep `_known()`. A picture with slots read for the first time alone does not push out a doubt that is still open.
- Where slots are taken back: undo, call `see` again with the doubtful picture's rows, None in those slots, and its own time; then put back the hovers made meanwhile through `_take`, where `_seen` shows their row.
- Where the whole picture is taken back: undo it, and put the hovers back without a slot.
- After either, `_number` is the newest picture's, so that the number of pages stays known.
- A row that `_take_back` handles (its slot is in `once`) is in neither `changed` nor a reason to end the doubt.
- `reopened` and `copy` leave no doubt behind.
- Where the same picture takes one slot back and shows something new in another, the first is taken back and the second becomes the new doubt.

**`MA/later.py`**: nothing changes in code. The text at its top says that a picture taken back leaves no `sights`.

**Tests, `tests/test_market_checks.py`**

- Criteria 1 to 7, for the visit's own checks and those taken over, and in the player's own shop.
- Every order of three pictures out of right, misread, covered, bar hidden, truly changed (and never back) and closed, on a page of three rows: a row has the check that the same pictures without the misread one give, or none. About 10 seconds in one process; split it by the first picture.
- Each field of `Checks` is taken back or named in `NOT_TAKEN_BACK`.
- Criterion 10, for D, and criterion 12.

**Five old tests change.** Each uses a row shown by one picture alone to end a check. The picture with the other row is now shown twice, and what they expect stays the same:

| File | Test |
|---|---|
| `tests/test_market_checks.py` | `test_a_check_that_ended_in_a_later_part_of_the_own_shop_s_visit_does_not_come_back` |
| `tests/test_market_groups.py` | `test_a_check_of_what_sold_here_is_not_given_to_the_piece_that_stands_there_now` |
| `tests/test_market_page.py` | `test_a_check_that_ended_is_not_shown` |
| `tests/test_market_page.py` | `test_a_row_whose_check_ended_is_not_checked_in_the_open_shop` |
| `tests/test_market_page.py` | `test_a_check_that_counts_for_no_row_is_not_shown_in_the_open_shop` |

The other 2,142 tests of `tests/test_market_*.py` passed in the trial as they are, and so did `tests/test_hidden_drawings.py` and `tests/test_count_hovers.py`. Should another one fail, the code is wrong and not the test, unless it too rests on one picture alone.

**`tests/test_market_random_shops.py`**: switch on the faults A and B.

**Done when** `tests/test_market_*.py`, `tests/test_hidden_drawings.py` and `tests/test_count_hovers.py` pass.

## Step 5: Documentation Sync

Evaluated against every documentation entry. Those that fire:

| File | What changes |
|---|---|
| `docs/design.md` [Design-Decision] | "How long a check holds": a picture that the next one contradicts is taken back, with the 2 seconds and the case of a removal; a shop opened again; the fuller check stays. "A visit in between": why the glance that read nothing still counts as an empty shop, with the measured cost of the other way. "Measured on made-up shops only": the new numbers. After the code review a dated line in the review history |
| `docs/release-notes/upcoming/2026-12-25-market-analyzer-a-check-is-not-lost-to-one-misread-picture-to-a-reopened-shop-whose-bar-was-hidden-or-to-a.md` [User-Visible] | `## Fixed`: a piece you hovered asks less often for a second hover, in plain words |

Those that do not:

- `docs/bundled-plugins.md`: it says that a piece hovered before does not ask again, which becomes more true. Nothing new is shown.
- `docs/capabilities/`: the same promise stands there.
- `README.md`, `docs/screenshots/`, `docs/plugins.md`, `docs/displays.md`: nothing they show or describe changes.
- `docs/privacy.md`, `docs/compatibility.md`: nothing else is read, kept or sent, and no reader's limit changes.

**Done when** `tcw validate` and `leafpeek check-rules leafpeek/` pass.

## Verification

- **The full suite once,** before the merge, behind `lockf -k /tmp/mac-heavy-tests.lock`, and on the Windows PC. `npm test` is not needed.
- **The stored pictures** of the four-page shop and the three Chrome folders, played before and after with a store in memory: the same checks, slots and visits. In the trial they were the same.
- **What no test can show:** how often the faults happen in play. After some weeks the owner's records can say how many checks ended, but not why.

## Criteria and steps

| Criteria | Step |
|---|---|
| 9 | 1 |
| 8 | 2 |
| 11 | 3, and 4 with the faults A and B |
| 1 to 7, 10, 12 | 4 |

## Blockers

`2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks`, recorded in the item. `bar-through-box` is none.
