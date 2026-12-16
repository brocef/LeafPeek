# Level digit 9

## Capability changes

- `reading/status-bar` changes: two-digit levels with a 9 (19, 29 … 89, 90 to 99) are read; today they are always
  `unreadable`. The record's Gaps stop listing the 9, and lose the two remarks the 7 and 8 made stale ("Level digits 7 to 9
  (not yet seen …)" and "a level with a 7 waits for its label to be checked"). The digits are artwork, the same on every
  computer, so this holds on the Mac, on Windows and from a browser alike.
- No taxonomy change.

## Problem

`Level.read` (`leafpeek/builtin/status_bar.py` lines 172–179) compares each badge tile, cut by `level_tiles` (lines 108–114),
for exact equality with the stored digits from `_levels()` (lines 150–153), and gives `unreadable` when any tile matches none.
The stored digits are `leafpeek/builtin/templates/level.json`, which holds `0` to `8` and no `9`. There is no windows overlay
for it (`leafpeek/builtin/templates/windows/` has no `level.json`), so `overlaid` (`leafpeek/engine/glyphs.py` lines 57–67)
gives every font set the same nine digits.

So at level 49 the level is never read. `ExpProgress` counts only accepted changes that include the level
(`leafpeek/helpers/exp.py` line 10), so the Progression Tracker counts no EXP gained and says "EXP not counted: level not read"
(`leafpeek/plugins/progression_tracker/main.py` line 22).

What the owner's material shows (checked for this spec with the repository's own `StatusBar().locate` and `level_tiles`):

- `auto-new-level-digit-20261216-130102` (99 frames, Mac, 1366 × 768): frames 000001–000020 have no status bar found
  (`unsupported_display_mode`); frames 000021–000099 all show two tiles, the first exactly the stored `4`, the second one
  shape that matches no stored digit.
- `auto-new-level-digit-20261216-130519` (81 frames, same window): all 81 frames show the same `4` and the same unknown shape.
- The report `report-level-20261216-130635` (one frame): the same two tiles; every other status bar value read.

The unknown shape, the same in all 161 frames that show it:

```
...........
...........
...........
...#####...
..##...##..
..##...##..
...######..
.......##..
..##...##..
...#####...
...........
...........
...........
```

No frame in either recording shows any other level: there is no level-up in them, so they cannot show the 48 before it.

## Goals

1. `level.json` gains the `9`, built with `leafpeek build-templates --levels-only` from one frame of each recording whose label
   gives `level: 49` and has been checked by the owner; `0` to `8` stay exactly as they are.
2. A committed crop of the Mac status bar at level 49 is read as 49, with every other value, by the existing status bar test.
3. A test over the owner's data (skipped without it) reads 49 in every frame of both recordings that shows the bar.
4. The capability record and `docs/compatibility.md` stop naming the 9 as a limit.

## Non-goals

- Levels of one or three digits (1 to 9, and 100 on): `level_tiles` returns no tiles unless there are exactly two
  (`status_bar.py` lines 109–112). That is item `2026-12-14-read-one-digit-and-three-digit-levels-…` (at request). This item
  only makes the 9 known for when that item lets those badges be read.
- Counting EXP while no level is accepted: item `2026-12-16-count-exp-gained-without-an-accepted-level-…` (at spec).
- How the badge is found or its tiles cut: unchanged.
- The equipment requirement digits, which also lack a 9 (see "Sweep" below): item
  `2026-12-13-requirement-digits-add-the-9-so-a-requirement-of-90-or-9-is-read` (at request).

## Design

Follow docs/recordings.md, "A new level digit", as the 5, 6, 7 and 8 were (commit ddcde015 for the last two).

1. **Labels.** Draft a label `level: 49` (other values may be left out) for `auto-new-level-digit-20261216-130102` frame
   `000099` and `auto-new-level-digit-20261216-130519` frame `000081`, `drafted_by` the agent. The owner checks each by eye
   from an enlarged picture of the badge, and the label is then written with `checked_by` the owner. `add_levels`
   (`leafpeek/tools/build_templates.py` lines 44–85) refuses a label without `checked_by`. Asking the owner is done by the
   session driving the item; it is a check of two pictures already recorded, not a new recording, so no collection task is
   needed.
2. **Build.** `.venv/bin/leafpeek build-templates --levels-only auto-new-level-digit-20261216-130102:000099
   auto-new-level-digit-20261216-130519:000081`. Expected output: `level digits added: 9; confirmed: 4`. The frames are at the
   status bar's own size, so neither is halved.
3. **Keep the recordings.** Both are given the category `new-level-digit`, since the template came from them (docs/recordings.md,
   "A new level digit", step 3). The report folder is left to the reports process.
4. **Committed crop.** `tests/fixtures/status_bar/level-49.png`: 568 × 34, the status bar only, cut from
   `auto-new-level-digit-20261216-130102` frame `000099` at the same place as `level-40.png` to `level-43.png`, with the
   character name's line painted over as in those crops and in `level-47.png` and `level-48.png`. Added to `EXPECTED` in
   `tests/test_status_bar.py` (the shared font set, since these are Mac pictures), so `test_the_status_bar_is_read` reads it at
   all four window sizes.
5. **Recording test.** In `tests/test_status_bar_recordings.py`, beside the `LEVEL_45` and `LEVEL_46` tests, one test per
   recording (or one over both), skipped when the recording is absent.
6. **Docs.** The capability's Gaps (`docs/capabilities/reading/status-bar/tcw-capability.yaml`) and line 6 of
   `docs/compatibility.md` ("levels with a 9" as the example of a reader's limit; use one- and three-digit levels instead).

**Why no Mac identity check.** docs/recordings.md step 4 requires it for digits added from Windows pictures; these are Mac
pictures. Beyond that, matching is exact equality (`status_bar.py` line 177) and the new shape equals no stored digit, so adding
it can only turn a tile that matched nothing into a 9. No reading that succeeds today can change.

**Why the 9 also works as a first digit (90 to 99).** An assumption, supported by the code and the data: `level_tiles` cuts
both tiles the same way (line 114), and the stored `4` already matches in both places, since `LEVEL_45`'s recording reads 44
(`tests/test_status_bar_recordings.py` lines 100–113). No picture of a level in the 90s exists to check it directly.

## Sweep for the same defect

Every digit template in the repository was checked for missing digits (shared files and windows overlays,
`leafpeek/builtin/templates/`). `bold12`, `bold14`, `changes`, `counts`, `mesos`, `names`, `numbers` and `minimap` (its
`letters`) hold 0 to 9. The windows overlays hold no digits, so they inherit the shared ones. Only two lack the 9: `level.json`
(this item) and `requirements.json`, the equipment requirement digits read by `_digits()` in `leafpeek/builtin/descriptions.py`
lines 102–105. The second already has its own item (Non-goals) and stays out of this one, since it needs a picture of an item
description, not of the status bar.

## Acceptance criteria

1. `git diff` of `leafpeek/builtin/templates/level.json` against the commit before the change shows only a `"9"` entry added,
   and that entry's rows are exactly the 13 rows shown under Problem. `0` to `8` are unchanged byte for byte.
2. The labels file of each recording (`labels.jsonl`) has a label for the frame named in Design step 1 with `level` 49 and a
   non-empty `checked_by` naming the owner.
3. `.venv/bin/leafpeek recording list` shows both recordings under the category `new-level-digit`.
4. `tests/fixtures/status_bar/level-49.png` is 568 × 34 and shows no character name (the name's line is painted over).
   `test_the_status_bar_is_read[...-level-49]` passes at all four sizes with `level` 49, `character_name` None and
   `character_name_folded` None, and the other values as frame `000099` reads them today: `exp` 510569, `exp_percent` 77.93,
   `exp_format` `number_and_percent`, `hp` 1228, `hp_max` 1557, `mp` 546, `mp_max` 1276, `job` `Bandit`. Run against the
   previous `level.json`, the same test fails on `level` (None).
5. The recording test passes on the owner's Mac: in `auto-new-level-digit-20261216-130102`, frames 000001–000020 give
   `unsupported_display_mode` and frames 000021–000099 give 49; in `auto-new-level-digit-20261216-130519`, all 81 frames
   give 49. No frame gives any other level or reason.
6. The capability record's Gaps no longer name the 9, nor the 7 or 8 as unseen or waiting; `docs/compatibility.md` line 6 no
   longer names the 9.
7. `.venv/bin/pytest` passes in full (the `LEVEL_45` and `LEVEL_46` tests included), `.venv/bin/leafpeek check-rules leafpeek/`
   exits 0, and `tcw validate` reports 0 errors.
8. In play on the Mac at level 49 (qa by use): the Debugger shows level 49, and the Progression Tracker's EXP gained rises as
   monsters are killed.

## Risks

- **A wrong label would make a wrong digit permanent.** The owner checks both labels by eye. Two further checks agree with
  49. The first digit is exactly the stored `4`. And the EXP each level needs, worked out from EXP and its percentage, rises
  steadily: about 555,700 at level 47 and 604,500 at level 48 (the `level-47` and `level-48` crops' values) and about 655,200
  here (511,772 at 78.11% in the report). A second 48 would have shown about 604,500 again.
- **The two recordings show the same moment twice** (EXP 510569 in both chosen frames), so the second only confirms the
  shape; it adds no new evidence about the label.
- **The 9 as a first digit is untested** until a level in the 90s is seen (Design, assumption). If it ever fails to match, the
  app records it by itself as it did here (`leafpeek/host/diagnostics.py` lines 27–47).
