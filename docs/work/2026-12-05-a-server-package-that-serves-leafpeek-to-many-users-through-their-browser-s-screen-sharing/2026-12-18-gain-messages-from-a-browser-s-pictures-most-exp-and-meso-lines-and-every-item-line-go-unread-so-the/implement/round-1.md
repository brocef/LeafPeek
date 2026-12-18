# Implement round 1

Built on Windows, branch `gain-browser`, following the plan and the six build instructions of plan review round 2 (comment
20261218T144501Z). The owner was playing on this PC throughout, so only the affected test files were run, one run at a time;
the full suite was not run.

## What was built

- **D1, the browser ink rule** (`leafpeek/builtin/gain_messages.py`).
  - `_in_range` calls `_in_range_browser` when `from_browser()`. That takes brightness (`status_bar.brightness`) within
    `BROWSER_SLACK` = 12, and tells yellow from white by blue (`BLUE_GAP` = 60).
  - `_phrase` and `_unread` use it through `_in_range`.
  - Outside a browser `_in_range` is unchanged, and a test compares it with the exact rule.
- **D3, items by drawing** (`_item_drawn`, used instead of `_item` when `from_browser()`).
  - The order is the ending, then exactly one count of 1 to 100, then exactly one name.
  - `_fits` asks for 90 % of the ink bright, 85 % of its lower right edge with the shadow, and at most `EXTRA` stray
    letter-like pixels.
  - Drawings are padded by `PAD` = 4 columns on each side, because a letter's ink can reach past its advance.
  - `_names(category)` is cached per font set. It holds every whole and shortened form, how far each reaches, and the
    longer forms that end with a space and each form.
  - Only names whose first column has 8 letter-free columns to its left are tried.
  - `items.names(category)` is new, in `leafpeek/tables/items.py`.
- **Instruction 1, a hidden beginning.** `_clearly_absent`: a shorter name is read only when, for every longer form that
  ends with a space and it, that form's beginning lies inside the line and less than half of its ink is bright. Otherwise
  the line is unread.
- **D4.** `gain_unread` follows D1 through `_in_range`.
- **D6.** `GainLine.drawn` is new. `Gains._tell` skips the read-twice wait below `SURE` for a drawn line
  (`leafpeek/helpers/gains.py`).
- **Tool.** `tools/measure_browser_gains.py FOLDER [--sheets]` is started by hand.
  - `measure(folder, out)` writes only to `out`. Run from the command line, `out` is the folder it is given.
  - It prints items by picture, place, name and count only.
- **Documents.**
  - `docs/compatibility.md` gets a "Read from Chrome on Windows" table: Supported at 2×, Untested at 1×. The note says
    messages can come and go between two pictures and links the picture rate item.
  - The gaps of `helpers/gain-messages` and `plugins/progression-tracker` are updated. The tracker's EXP comes from the
    status bar.
  - `docs/design.md` section 8.4 gets the browser rules.
  - A release note goes under "Fixed".

## Changes from the plan

- **`EXTRA` is 14, not 10** (instruction 5). Of the 10 lines a person reads that were unread, 5 (001017/0, 001039/0,
  001069/1, 001151/1, 001191/1) failed only because of the stray pixels: 12 to 13 against 10, with 100 % of the ink bright
  and 100 % of the edge shaded. At 14 they are read. So are 001105/2 (strength 0.48) and 001172/2, both checked by eye.
  Nothing is read wrongly. 20 reads the same 45 lines as 14.
- **The faded-number test in browser pictures** asks for 20 of 40 read on noisy ground, not 25. 22 are read, and none
  wrongly, which is what the test is for.
- **The 50 ms limit** is printed by the tool, not tested (instruction 2).

## Measured on the 240 pictures (`tools/measure_browser_gains.py`)

- Line places ending in a bracket: 1023.
  - Read: 283 EXP, 282 party EXP, 77 meso and 45 item.
  - Unread: 262 fainter than 0.6, and 74 at 0.6 or more.
- EXP and party EXP read one above the other: (18, 4) 138 times, (6, 1) 41, (33, 7) 47, (12, 2) 26, and (45, 5), (30, 3)
  and (10, 1) once each. Each EXP amount always has the same bonus.
- Items read: 45, each checked by eye on the crops and listed in `tests/test_browser_gains.py` (`CHECKED`).
  - Green Mushroo...: 19.
  - Lupin's Banana: 18.
  - Delicious Snow...: 3.
  - Red Potion: 3.
  - Orange Potion: 1.
  - Lupin Doll: 1.
  - All are x1. None is wrong.
- Of the 44 item lines a person reads at brightness 160 or more, 40 are read. The 4 not read:
  - 001011/3, 001013/2 and 001038/3: no ending fits. A monster, the map's artwork or a faded strip crosses " earned.
    (Category)".
  - 001038/1: its bracket is at 0.43, below `FAINTEST`.
- What the `gains` helper tells over the pictures:
  - EXP: 5550, which is 57 % of the status bar's rise of 9726.
  - Mesos: 3966, from 76 messages.
  - Items: 41.
- **What instruction 1 costs:** one read, 001041/5, "Arrows for Bows" at strength 0.48. It is unread because longer Use
  names end with it, and their beginnings could be there.
- **Time** (instruction 2), on this PC while the owner played the game on it, so not idle:
  - reading the message area takes 2.0 to 2.1 ms at the median, 8.4 to 8.8 ms at the 95th percentile and 13 to 18 ms at
    most, over two runs;
  - the first picture took 10 to 15 ms;
  - making a category's drawings is paid once, by the first line whose ending fits that category: Equip 1.4 s (16,406
    shown forms), Use 0.31 s, Etc 0.14 s, Setup 0.09 s, Cash 0.06 s;
  - in this run the first Use line paid 0.31 s, and the first Etc line 0.14 s.

## Tests

New, and seen to fail on the old reader: with the two `from_browser()` branches removed, 49 of `tests/test_gain_messages.py`
fail.
- `tests/test_gain_messages.py`:
  - each phrase at strengths 1.0, 0.8 and 0.6, on three grounds and in two colours, in browser pictures;
  - a faded number, and a 3 that the ground nearly makes an 8, in browser pictures;
  - the exact rule outside a browser;
  - unread lines told in browser pictures;
  - items whole, shortened and x100, over dark ground and over pale sky;
  - a hidden count, x101, and a name not in the table;
  - a name that ends another;
  - a hidden beginning, and the same picture read as "Axe" when the table has no "Blue Axe", so the test shows the rule
    itself;
  - two names drawn alike.
- `tests/test_gains.py`:
  - a drawn item seen once at 0.7 is told;
  - an undrawn one at 0.7 still waits;
  - a drawn item seen in two pictures as one line is told once.

  `Screen` now keeps each line's fields with `dataclasses.replace`.
- `tests/test_browser_gains.py`:
  - the tool on three made browser pictures in a temporary folder, writing only `gain-reads.json` in the folder it is
    given;
  - over the owner's 240 pictures (skipped without them): at least 600 EXP and meso reads with agreeing pairs, every item
    read in `CHECKED` and at least 34 of the 44 read, and the helper telling 50 to 100 % of the EXP rise and at least 30
    items.

Runs on Windows:
- `pytest -n 0` over test_gain_messages, test_gains, test_browser_gains, test_browser_like, test_browser_recordings,
  test_items and test_rules: 373 passed, 11 skipped.
- `leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: clean.

The full suite has not been run: it waits until the owner stops playing.

## Follow-ups

- Counting a repeated line at one picture a second (D5) waits for the picture rate item,
  2026-12-18-the-browser-share-sends-pictures-often-enough-that-a-gain-message-is-not-missed-between-two-of-them.
