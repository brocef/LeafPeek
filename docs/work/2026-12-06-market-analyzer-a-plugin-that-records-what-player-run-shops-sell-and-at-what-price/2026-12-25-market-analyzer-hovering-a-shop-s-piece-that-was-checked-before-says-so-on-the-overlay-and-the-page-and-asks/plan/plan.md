# Plan: a hover on a piece that was checked before says so, and asks for nothing

`MA` stands for `leafpeek/plugins/market_analyzer`. "Criterion" and "section" are the spec's. The tests pass after each step.

Python is the main tree's, from the worktree's top folder: `/Users/brian/Projects/LeafPeek/.venv/bin/python -m pytest <files>`.

## Step 1: which one row the description belongs to, for what is told

Nothing uses it yet, so nothing a player sees changes.

**`MA/hovers.py`**

- Add the code `CHECKED = "checked"` beside `KEPT`.
- Add the property `Places.one_row -> tuple[Row, Spot] | None`: rules 1 to 3 of section 2.
  - The page is `_last_page`; the rows are `_known` of that page with those of the hover over them.
  - None without a hover, without a page, while `_old` is set, or where a row of `in_question()` was never read.
  - The rows that can be it: `numbers.may_be(row)`. Where neither name nor stats read: the row in question, if it is the only one.
  - None too for a named item that needs no check as far as is known (`Numbers.needs_check`), or where `clear_above` fails.
- It changes no field of `Places`, and `look`, `row` and `_why` stay as they are.

**`MA/checks.py`**

- Add `Checks.one_named(can_be: Callable[[str], bool]) -> bool`: every slot of the shop was seen, and just one shows a name for which `can_be` holds. It is rule 6 for a page that is not known.
- `_only` asks the same of a whole row. Share the part "every slot was seen" between the two.

- Add the property `Places.unread_slot -> Spot | None`: the one slot in question where its row has not read since the shop was opened, for rules 1 and 2 of section 2a. The page must be known.

**`MA/later.py`**

- Add `seen_then(checks, spot, fits) -> Check | None`: rules 4 to 6 of section 2a.
  - The row that the newest earlier visit showed there comes from `origins`. What a slot's origins say is asked in one place by `_says` and by this, so take that part out of `_says`.
  - That row is put into the slot, and `taken_over` and the visit's own `sights` are asked as `follow` asks them.
  - It changes nothing but a stored answer to the same question (`Checks.guess`), since it is asked with every picture.

**`tests/test_market_seen_before.py`**

- `seen_then` in a second visit whose row is covered: the check, or None for each case of criterion 17. The visit's checks are the same before and after.

**`tests/test_market_checks.py`**

- `one_row` at every height of the mouse beside each kind in `NEIGHBOURS`, with the row read and covered: the hovered row or None, never the neighbour.
- None after a turned page, with a row well above unread, and at an edge with two rows of the name.
- `one_named` in a shop of one page, of three pages all seen, of three with one not seen, and with two of the name.

**Done when** the new tests pass and no other test in that file changed.

## Step 2: "checked already", on the page and the overlay, and the host's line

This is the change that a player sees. It stands alone, since step 1 has its parts.

**`MA/main.py`**

- `_checked_already(now)`: the reason and the row. `CHECKED` with `one_row`, if rules 4 to 6 hold; else `CHECKED_EARLIER` with `unread_slot`, if `later.seen_then` gives a check with these numbers. (`_checked` is taken: it is a time.)
  - The numbers must all read, or `places.sure` must hold, or the same slot was said to be kept or checked just before and that still stands.
- `_agrees(numbers, row, spot) -> bool`: rule 5. It looks up the check as `_keeps` does, and compares the stats, enhancements left, (+N) and gender, each only where it read.
- `_check`: ask `_checked_already` after the first `later.follow` and before the loop that adds the checks of `ties`. So a check that this picture makes is not "already".
- `_tell`: a new argument for it. Where it is given, the reason is `CHECKED` and the row is that one, before all other reasons.
- `_tell`, `holds`: for `CHECKED` ask `_agrees`, for `KEPT` still `_keeps`.
- `_tell`, `codes`: for `CHECKED`, every part of the hovered item in `unread` (reader `descriptions`, `box` 1, any part but `box`), so that the host's line gives way.

**`MA/under_mouse.py`**

- `WORDS[CHECKED]` and `WORDS[CHECKED_EARLIER]`, as in section 1. The item's name never stands before them, so they are not in `OF_THE_ITEM`.
- `see`: it remembers the slot for which this hover made a check, and says `KEPT` where `CHECKED` comes for that slot, until the hover ends (section 1). `_at` is set for all three.
- `CHECKED` and `CHECKED_EARLIER` stay without being found again only over one picture that is not sure.
- `miss`: they go with their check, as `KEPT`. A row that reads now, and had its check before, gives `CHECKED` and not `KEPT`.
- The overlay's words of `KEPT`, only while a part does not read.
- `lines`: no `Stats not read` with `CHECKED`.
- A small method says whether something was said of a slot and still stands, so that `main` does not ask `_stands` itself.
- The text at the top of the file: the overlay's line is there while something is missing, or when the row is checked already.

**`tests/test_market_under_mouse.py`**

- New tests for criteria 1 to 12 and 15 to 18, with a helper that checks a piece and then either waits 9 seconds or closes the shop for a day. Use `Both` wherever the host's line is asked for.
- Criterion 9 is the most important one. Play it as the trial did: both rows, 36 heights, with and without the maker's line, read and covered, with and without stats, and the other row alike, at another price and never read.
- Criterion 14: compare two dumps of the database, of the same pictures with `_checked_already` as it is and replaced by one that gives None. The pictures must reach `CHECKED_EARLIER` too.
- These ask for the old silence or words, and change:
  - `test_a_row_that_is_checked_already`
  - `test_nor_when_the_mouse_moves_over_a_piece_whose_name_does_not_read`
  - `test_ten_items_quickly`: in its second round the pieces are checked, and the sentence comes with the first picture
  - `test_a_box_of_which_nothing_reads`: only its last line
  - `test_a_kept_piece_does_without_its_name`: the pointer lies on the name, so the overlay has `Kept for this row` in place of LeafPeek's own line
- `test_kept_is_not_said_of_another_piece_at_the_same_price` and `test_a_row_that_is_checked_already_while_the_bar_is_hidden` pass unchanged in the trial. If one fails, the code is wrong and not the test.

**Done when** the files `tests/test_market_*.py`, `tests/test_hidden_drawings.py` and `tests/test_count_hovers.py` pass. No stored drawing should change.

## Step 3: the sentence for an item that needs no check

**`MA/under_mouse.py`**, `lines`: where no reason is given, the name is in the item table (`items.all_named`), and `needs_hover(name)` is false, the third line is `This item needs no check.` The overlay's `line` does not change.

**`tests/test_market_under_mouse.py`**

- New: criterion 13, also for a name that is in no table, which gets no sentence. (The tests' Stone Golem Hat is such a name.)
- These hover an Opal or a potion, and change: `test_an_item_that_needs_no_check`, `test_a_line_goes_at_once_with_its_item`, `test_a_pointer_on_the_name`.

**Done when** the same files pass as in step 2.

## Step 4: Documentation Sync

Evaluated against every documentation entry. Those that fire:

| File | What changes |
|---|---|
| `docs/design.md` [Design-Decision] | "What the player is told of a hover": the overlay has a line also for a row that is checked already; the rules in short; a row not read yet, whose piece an earlier visit checked; the host's line gives way. After the code review a dated line in the review history |
| `docs/bundled-plugins.md` [Bundled-Plugins] | The sentence on "Under the mouse", and the overlay's line |
| `docs/release-notes/upcoming/2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks.md` [User-Visible] | `## Changed`: what is said now, in plain words |
| `docs/capabilities/plugins/market-analyzer` | The description: told that a row is checked already. The gaps: not where two rows can be the item, or where the scroll bar is hidden and another page can have such an item, or the row has not read in this visit |

Those that do not:

- `README.md`: it does not go into what is said under the mouse.
- `docs/screenshots/`: `market-analyzer.png` shows "Under the mouse" with no item, and `overlay.png` has no such line. Both were looked at.
- `docs/plugins.md`, `docs/displays.md`: `Explains` and the view's `now` stay as they are.
- `docs/privacy.md`, `docs/compatibility.md`: nothing else is read, kept or sent, and no limit of a reader changes.

**Done when** `tcw validate` and `.venv/bin/leafpeek check-rules leafpeek/` pass.

## Verification

- **The full suite once,** before the merge, behind `lockf -k /tmp/mac-heavy-tests.lock`, and on the Windows PC.
- `npm test` is not needed: nothing under `web/` changes.
- **What no test can show,** for the owner's round of qa: whether the line on the overlay helps or is in the way while shopping, and whether it comes soon enough over a shared picture from a browser.
- `tools/count_hovers.py` prints the new reason `checked` without a change. On the stored browser pictures it can say how often the sentence would have come. It reads the owner's data folder, so the orchestrator runs it, if at all.

## Criteria and steps

| Criteria | Step |
|---|---|
| 1 to 8, 10 to 12, 14, 15 | 2 |
| 9, 16 to 18 | 1 for the row, 2 for the words |
| 13 | 3 |

## Blockers

None. The faults A to D of the spec's section 6 have an item of their own, `2026-12-25-market-analyzer-a-check-is-not-lost-to-one-misread-picture-to-a-reopened-shop-whose-bar-was-hidden-or-to-a`, and nothing here depends on it.
