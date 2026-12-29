# Built: a seller's name from Character Info

Branch `next-character-info-build`, worktree `.claude/worktrees/character-info-build`, made from `next-unread-seller` 4ca54d6c7. It has no conflict with `main` at 0716394fe, by a trial merge that wrote nothing. It answers no rejection: this is the first round.

## Done, by the plan's steps

1. **The gates.** Not answered here. They need recordings from Windows, see "Not proved".
2. **What the shop shows of a name:** `reader/src/name_box.rs`, the three fields of `PlayerShop`, and `coin_hidden`.
3. **The window:** `reader/src/character_info.rs`, hidden in a report's picture (`showable.rs`), left out of the comparison with Python's books.
4. **The name in the shop:** `market/src/analyzer/window_name.rs`. `rows` asks it before anything else, and `seller`, `likely_world`, `shop` and `step` ask it whether a name is refused.
5. **The advice:** five lines on the game and on the page, under the line of today.
6. **Windows alone is switched on.** The time is below. The Mac and the browser wait for their pictures.
7. **Documents and records:** `bundled-plugins.md`, `plugins.md`, `design.md` (6.5, 12.5, the table of what a report may show, the review history), `privacy.md`, `compatibility.md`, the release note. Capabilities `reading/player-shops` and `plugins/market-analyzer` changed, term `character-info-window` new.

**Prices kept without a name before the click** count once, as the seller's. The look stays as it was stored and gives way by its title (`prices::Recorded`). The test plays the whole way: a look long enough to be written, the click, another page, then two more shops, and the value is of 3 shops and not 4. An item that only the look has, from a page not seen again after the click, counts by the title.

## Tests, run just now

- `cargo dev test`: 1,198 passed, 0 failed, 20 left out, all answer books equal, no warning of clippy.
- `npm test`: 1,321, 14 and 26 passed. The official web app's `npm test`: 1,134 passed. Its `test:full` was not run.
- Python: `test_now.py` and `test_built_app.py` pass. `test_rust_reader_in_browser.py` fails 3 of its tests, see "Found beside it".
- `check-rules` on `rust/` and `leafpeek/`, and `tcw validate`: nothing found.

**Planted faults:** 51, one at a time, each noticed by a test. In the first round 8 passed unnoticed. Five got a new or sharper test. Two showed code that did nothing, which is gone: a count of pictures beside the 2 seconds, and forgetting a name that was refused already. The eighth was no fault, and was replaced by one that is: a letter's ink hangs together, so it is never known in part.

**Wrong windows** (criterion 2): 2 and 3 of 1,000,000 pass, in the letter sets of the Mac and of Windows. 20 may.

**Stored pictures on this Mac:** of 1,500 taken at random 341 show a shop, and none the window or a part of it. So no recorded shop gets a name from it here, and none a wrong one.

**The time of one picture,** every panel read, median of 600, old code and new code on the same made pictures:

| Picture | Before | After |
|---|---|---|
| No shop | 2.40 ms | 2.40 ms |
| A shop without the window | 4.88 ms | 5.3 ms |
| Both windows | 4.87 ms | 5.95 ms |

On the Mac and from a browser the window is not looked for.

## What the plan and the spec got wrong

- **The corners.** The spec says that none of them is in 600 pictures without the window. That rested on the pixels behind the round corners. Without these, the upper left one is in 142, the upper right in 106, the lower left in 33, the lower right in none. So alone only the lower right one counts as a sign of the window. Criterion 6 holds for that corner, the title and the two side edges.
- **The title alone gives no place,** since where it stands in the window was recorded nowhere. It says that the window is there. The place needs two corners, or one corner and the title.
- **No answer `"no_shop"`.** The window is looked for beside a shop alone, or every picture without a shop would take longer.
- **`coin_hidden` reaches the plugin through `state.unread`,** since the reader has no value then.
- **Python, YAML and web files changed,** though the plan said none: lists of panels, the sentences of "Reading now", two tests, and the built app.
- **The right edge alone is not hidden in a report's picture,** nor is a lone lower right corner: seen loosely, both are in other windows. The rest of the window hides all of it.
- **"In two pictures at least"** needs no rule of its own: 2 seconds lie between two pictures.

The plan has the first three corrected in its text.

## Not proved

Only recordings from Windows can show these, and the plan lets nothing be merged before gate 3 is answered:

- **Gate 1 and 3:** that title and frame are the same for every seller, and that the shop stays in sight while the window opens. If it does not, no name is ever taken.
- **Gates 2, 10 and 12, and criterion 19:** the real pictures of the three shops through the finished reader. The command, on the Windows PC:
  `LEAFPEEK_CHARACTER_INFO=shop-seller-name-20261228,shop-seller-name-covered-20261228,shop-now-162220 cargo test --release -p leafpeek-reader --test character_info -- --ignored --nocapture these_recordings`
- **Gates 4 and 5:** what the game does with the open window when a shop is closed, or another one opened. The design holds either way.
- **The tests on Windows** were not run.

## Found beside it

- `tests/test_rust_reader_in_browser.py` fails for the neighbour's change: its sentence on the page ("or the shop's title") and its two tables `unnamed` and `unnamed_rows` are not left out of the comparison with Python. None of the differences is of this item. `main` has the same test without them.
- `pictures_between_two_looks_change_nothing_but_what_is_shown` failed in an earlier run, on this branch and on 4ca54d6c7 alike, by its count of steps. It passed in the full run.
