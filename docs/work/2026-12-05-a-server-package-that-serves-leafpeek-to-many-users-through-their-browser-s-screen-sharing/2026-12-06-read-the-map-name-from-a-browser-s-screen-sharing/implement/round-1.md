# Implement round 1

Branch `browser-map`, worktree `.claude/worktrees/browser-map`. The code is in commit `3acf0ca5`. It answers no rejection.

## What was done

1. **The search** (`leafpeek/engine/find.py`). `Finder.near` can take a limit for each channel. Its other users pass none and keep theirs.
2. **The minimap** (`leafpeek/builtin/minimap.py`). From a browser at double size the button, the bar and the full title are read by near colours.
3. **Tests** (`tests/test_minimap_browser.py`, 202, about 12 seconds), with eight crops of Chrome's pictures and three of own captures. The crops hold only
   the title's area, and no player's name. One test reads the owner's data folder and is skipped without it.
4. **A collection task** (`tasks/minimap-browser-windows.yaml`) for titles from Chrome on Windows.

## Test result

- The related test files, in two runs: 1382 passed, 36 skipped; and with the documents' tests 1043 passed, 1 skipped. Some files are in both.
- The full suite was not run.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- **On the code before the change** 99 of the 202 new tests fail. The other 103 expect that no wrong map is given, which is also true when nothing is read.
- **Each rule broken once:** 41 changes, and 40 made a test fail. The one left only limits how many readings are kept in memory once there are too many;
  the answer is "none" either way.
- At first six changes were not seen. Two rules were then removed as needless, and tests were added or sharpened for the others.

## Measurements with the built reader

**Before and after**, every value of every built-in reader:

| Pictures | Values the same | Changed |
|---|---|---|
| 546 in `browser-check/` | 9,862 | 1,058, all of them `map` or `minimap_edge` |
| 154 own captures | 3,080 | 0 |

- The 34 with a title: no map before, the right map now in all 34.
- The 495 from Windows: "not_open" before; now "no_name_shown" and the edge 141.

**Made pictures**, sent as both systems send them, at four starts:

| | Right | Unread | Wrong |
|---|---|---|---|
| 101 own captures with a title | 808 | 0 | 0 |
| 375 titles on the bar, with each letter set | 6,000 | 0 | 0 |
| 371 full titles, Mac letters | 2,962 | 6 | 0 |
| 18 full titles, Windows letters | 144 | 0 | 0 |
| Nine forms of the hand over the title | 972 | all others | 0 |

The 6 unread are the Repair Shop, Armor Shop and Weapon Shop titles, as a Mac sends them at a start a column off.

**Covers over the last letters**, where the letters left are another title (363 full, 438 on the bar). Wrong maps:

| Cover's colour | Browser | Own capture |
|---|---|---|
| The panel's own | 146 | 146 |
| The bar's own | 407 | 407 |
| (206,189,155), about 2 from the panel's | 86 | 0 |
| A colour that differs from the panel's only in blue | 0 | 146 |
| Every other colour tried | 0 | 0 |

**Times were not measured.**

## What the plan or spec got wrong

Both were written after the measurements, so the mistakes were in the first tries at the rule:

- One limit for all channels found no button, since its orange is up to 92 off in blue.
- The first limits for the bar and the panel let covers of the windows' greys and pale blue pass, and a shorter name was read. Hence the limit of 1 on the
  bar, the check for the bare panel before and after each reading, and the two thirds of certain ink.

## Known limits

- The covers in the table above.
- No title from Chrome on Windows was seen, so neither the panel nor the letters were measured there.
- No real picture starts a column off.

## Records changed

- Capability `reading/more-panels`. No taxonomy term changed.
- `docs/design.md`, `docs/compatibility.md` and the release note.
- The QA plan is in the spec. It was not posted as a comment, since this session may not run that command.
