# Plan: read a player shop's scroll bar through an item description that lies over it

"Criterion N" is the spec's. Each step begins with its tests, seen to fail, and ends with the near test files passing. Each new limit is broken once to see a test fail.
Heavy runs go behind `lockf -k /tmp/mac-heavy-tests.lock`. Nothing is written into the data folder.

## 1. The pieces the tests need

Files: `tests/fixtures/shop-bar/` (new, with a `README.md`), `tests/shop_bar.py` (new), `tests/test_shop_bar_fixtures.py` (new).

- **From `recordings/four-page-shop-2026-12-25`, the bar alone** (window columns 204 to 228, rows 154 to 392; no name can be in it): 24 pieces, at each of the four places at least four. Among them pictures
  57, 152, 194, 199, 228, 232, 247, 311, 350, 407, 416 and 460.
- **Boxes to lay over a made-up bar:** 12 real boxes as they lie over the list, each split into what is ground, what is panel and what is solid. They hold only the box itself, cut from below the shop's names; the chat and all that is behind the box are left out.
- **From `browser-check`, the bar alone:** the 10 pictures that stay unread, 12 that read now, and the dialog "To sell" lying over the bar (number 246 of the last folder).
- Each piece is looked at before it is added, for names.
- **The four-page shop's true pages,** by picture, which the tests on the whole recording use: 1-51 at 0, 52-67 at 124, 68-124 at 62, 125-174 at 124, 175-230 at 186, 231-232 at 124, 233 at 62, 234-272 at 0, 273 at 62, 274-286 at 124,
  287-407 at 62, 408-479 at 124.
- `tests/shop_bar.py`: `bar(place, look, arrows)` draws a bar, `under(bar, box, right, down)` lays a box over it by the two blends, and `sent(bar, system, start)` sends it as Chrome does.

Done when the test shows that a drawn bar under its own box equals the real piece, within 1.6 in each colour.

## 2. The two other looks of the thumb

Files: `leafpeek/builtin/templates/player-shop-thumb-held.png` and `player-shop-thumb-lit.png` (new), `tests/test_shop_bar_fixtures.py`.

- The held one is cut from picture 232 of the recording. The light one is the most common colour of each pixel over the 18 different pictures of it (225-227, 238-247, 290-292, 401, 402, 412, 413), with the pixels that the hand hides in most of
  them see-through: the lower right part, and what has one of the hand's or its red arrows' colours.
- They are cut once, as the bar's other pictures were, with no tool kept for it. Where they come from is said beside the code that loads them.

Done when the two pictures equal every pixel of the thumb in the pieces of step 1 (228, 232, 247, 407) that neither the hand nor its arrows cover.

## 3. The rule

Files: `leafpeek/builtin/shop_bar.py` (new), `tests/test_shop_bar.py` (new).

- `place(bar) -> int | None`, on the bar's 239 rows and 25 columns, with nothing of the window around it.
- The spec's design 1 as constants with their measurements beside them: the ways a pixel is seen (`GROUND`, `PANEL`), the limits for exact and for browser's pixels, `LEAST` 60, `AGAINST` 8, `AHEAD` 20, `BESIDE` 3, `ARROW_SEEN` 100.
- Each side column has to fit the track in more than half of the rows seen there, in plain sight or not (`COLUMN`, `ALIKE_IN_A_ROW`; criterion 11). One pixel was asked at first, and was not enough.
- **Written for speed,** since a browser's own Python is the slowest place it runs: the colours of the thumb seen in each way are worked out once and kept (`functools.cache`), each colour is looked for once in the whole track, and the counts are taken over all 187 places at once.
- It is a file of its own, so that it can be tested alone. Nothing uses it yet.

Tests: criteria 3, 4, 6, 7 (its part here), 8 and 11; every one of the 187 places under each of the 12 boxes; the pieces of step 1; and the dialog over each place.

## 4. The reader uses it

Files: `leafpeek/builtin/player_shop.py` (`_scrolled` and the docstring), `tests/test_player_shop.py`, `tests/test_player_shop_browser.py`, `tests/test_remembered_on_real_pictures.py`,
`tests/fixtures/windows/covered/crops.json`, `tests/data/player-shops-from-chrome.json`.

- `_scrolled` asks today's rule first and the new one only where that gives nothing. A short list is told as today, before the new rule.
- The expected values that change are those the spec names, and no other. Each gets the true place, and each of those tests keeps a case that stays unread: a solid cover over the thumb.
- `test_remembered_on_real_pictures.NUMBERED` also takes a number with a question mark (`10?.`), which the Debugger writes when only the last page is known.
- `git diff` shows no change under `leafpeek/plugins/` and `leafpeek/helpers/` in this step (criterion 13).

Done when the near files pass, `tests/test_reader_in_browser.py` among them, run and not skipped (`-rs`).

## 5. What the plugins get out of it

Files: `leafpeek/plugins/market_analyzer/visits.py`, `tests/test_market_own_rows.py`, `tests/test_market_checks.py`, `tests/test_shop_slots.py`.

- **The sale that would be lost (criterion 14, the spec's design 8).** `_at_top` keeps what was last read at each place until that place is read again. First the test: a sold row covered in every other picture. Then made-up runs of pictures through the visits
  before and after: the same rows read give the same sales. This is the only change to a plugin's code.

- Criterion 9: a hover on page 2 with the bar under the box stores its check with its slot.
- Criterion 10: fault C with the bar read, and, as today, with it hidden by a solid cover.
- Fault B as it is today, so that the item that has it finds a test to turn round.
- A page turned while the box is open: the first picture with the new bar and unread rows ties nothing to the old page.

If a test here asks for another change in a plugin, stop: the spec says that none is needed.

## 6. Measure again with the built code

Files: `tools/measure_shop_bar.py` (new), `tests/test_measure_shop_bar.py` (new).

- **Real pictures:** folders in, with pictures at any depth; counts out, for each folder by itself and together: places read with today's rule alone, with both, and those that differ. `--leave-out FOLDER` passes a folder over.
  With `--truth FILE` it compares with known places; where several pictures have one file name, the file gives enough of the path to tell them apart.
- **Pictures with the same pixels of the bar are counted once** (`--once`), and a damaged picture is counted and passed over.
- **`--list`:** for each picture in which the two differ, its file name, its folder's number, today's place and the new one. Nothing else of a picture is ever printed. `--show-folders` writes the folders' names, which can be a shop's.
- **`--crops FOLDER`:** the bar's 25 columns alone of each of these pictures, with the new place marked, for a look by eye. The folder is named by the caller and refused inside the repository.
- **Made-up ones:** `--made N` for boxes, hands, solid covers and another window's bar under a box, with today's rule beside it.
- Criteria 1, 2, 5 and 12, **with the built rule, which compares all 187 places,** and not with the trial, which compared the best 12. The time is taken with nothing else running.
- **Time in a browser's own Python,** with the Chromium and the downloads that `tests/test_reader_in_browser.py` uses. The aim is 10 ms a picture; the round says what it is.
- The tool has to run on Windows as it is: only `leafpeek`, NumPy and OpenCV, no path of the Mac in it.

The numbers go into the item's `implement/round-1.md`, and into the documents of step 8.

## 7. The recordings on Windows, before the merge

**The merge waits for this step.** No picture from there had a part in the limits, and no exact picture of a box from Windows has been measured. The orchestrator has the Windows session run it on this branch.

What is there (counted by that session): 493 own captures with a player's shop. 205 have a description over the bar, 107 of them with different pixels, and 46 of those are unread today.
They lie in `recordings`, `debug`, `reports` and `tasks`. `browser-check/player-shops-20261219` is left out or read by itself: its own captures were taken beside the browser's pictures on which the limits were set.

In PowerShell, from the worktree's top folder, in one line, where `DATA` is the data folder and `LOOK` a new folder outside the repository:

    & "MAIN_TREE\.venv\Scripts\python.exe" tools\measure_shop_bar.py "DATA\recordings" "DATA\debug" "DATA\reports" "DATA\tasks" --font-set windows --once --list --crops "LOOK"

**It passes when all of these hold:**

- no place that is read today changes;
- none of the new places is wrong by eye, in the crops;
- the number that stays unread is reported. It has no limit of its own.

**Done on 2026-12-25 at 2d23a1de, and passed.** The numbers are in `implement/round-2.md`.

## 8. Documentation Sync

- `docs/design.md` **[Design-Decision]:** the paragraph on the player shop's scroll bar (section 10's reader list); section 8's known limit "A description hides the bar"; and the two places of section 12.5 that say the same.
- `docs/compatibility.md` **[Compatibility]:** the lines for player shops from Chrome on Windows (places read, and what stays unread) and from Chrome on a Mac.
- `docs/release-notes/upcoming/2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it.md` **[User-Visible]**.
- `leafpeek/helpers/shop_slots.py`'s docstring, which also says "A description hides the bar": now only where the item's picture lies over the thumb. No code in it changes.
- The two capability records: what is read now, and the gaps that go or stay.
- Not needed: README, bundled plugins (it does not speak of the bar), examples, displays, plugins, privacy, screenshots, recordings, items, game data, CONTRIBUTING (it lists no measuring tools), AGENTS.

## Order and neighbours

- **Nothing blocks this item.** It touches no file of the branch `checked-before`, but for `tests/test_market_checks.py`, where both add tests at the end. Whichever is merged second takes both.
- The item with faults A to D comes after both: with this one built, C is left only for a thumb that is really hidden, and B stays whole.

## Verification that tests cannot give

- **Windows, own capture:** step 7.
- **A browser with the mouse on the thumb,** and a five-page shop: no picture of either exists. The quality check covers the first.
- **In play:** the comment "QA plan" on this item.
- One full run of the tests before the merge, then `leafpeek check-rules leafpeek/` and `tcw validate`.
