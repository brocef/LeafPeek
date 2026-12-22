# Implement, round 2

Branch `server-part-6a`, worktree `.claude/worktrees/server-part-6a`. It answers `review/round-1.md`: its seven findings and nothing more. Steps 5 to 9 of the plan are not begun.

## The findings

Each was first shown by a test that failed, except the fourth and the seventh, as said there.

1. **Gain messages over dark ground: accepted.** In a part, each right edge the game's picture can have is tried (the picture's own end, and those of 4:3, 16:10 and 16:9 between black bars). The one that puts
   the panel in its named place counts; when none does, or more than one, the panel is lost. `GainMessages._in_a_part`, asked by `analyse` for parts only.
2. **A kept picture with old areas: accepted.** `_keep_picture` is given this picture's own areas.
3. **Damaged PNGs: accepted.** The checksums of `IHDR`, `IDAT` and `IEND`, each row's filter byte and the longest side are checked before the decoder.
4. **The learning test: accepted.** The new one learns an unknown item from three whole pictures, and nothing from three parts. With the learner changed as the reviewer did, it fails.
5. **A covering description: accepted.** The learner learned an item's picture from parts that named the place of a description that had closed. A named panel that is not found now has the reason
   `not_in_its_place`, and never `not_open`, so item pictures are learned from whole pictures only. That a covered picture was really learned was not shown: the slot's frame is checked too.
6. **An old HP of 0: accepted.** `Deaths` counts a look only when HP's `read_at` moved.
7. **Slow pixel data: the fault is real, the proposed rule is rejected.** See below.

## Finding 7: why there is no rule

Times are for all of `pixels_of`, four channels, on a loaded Mac (load 33 to 60).

| Picture | An attack | The same picture stored plainly |
|---|---|---|
| 1280 × 720 | 0.8 s (up to 1.0 with another kind of block) | 6 ms |
| 2560 × 1440 | 3.6 s | 27 ms |
| 4000 × 4000 | 8.5 s | 72 ms |

- **What costs the time** is an empty block with a code of its own, 12 bytes each. Our own unpacking takes about 40% of it, the decoder most of the rest. Empty blocks without a code of their own cost 0.02 to 0.1 s.
- **Real pictures** (noise, black, made screenshots, differences, half noise, soft noise; three and four channels; levels 0 to 9; OpenCV's five strategies at levels 1 and 6) take at most 106 ms. They give at least
  0.9997 bytes for each byte put in, in steps of 64 KB, and 0.998 in steps of 4 KB.
- **So a safe bound lies just below 1**, and padding in one stretch gives 0. But padding spread evenly gives **1.07** in steps of 64 KB and **1.0** in steps of 4 KB, and takes as long. The byte limit allows
  as many bytes in as come out, so an attacker can always give as much as noise does. No bound on that ratio tells them apart.
- **What would help:** the session service limits the time of each player's pictures (now in the spec's section 12). Giving the decoder the unpacked data stored plainly would save the decoder's share, but not our own.

## The same fault elsewhere (findings 5 and 6)

Looked at: everything in `leafpeek/` that uses `visible`, `read_at`, `not_open`, `state.areas()` or counts looks.

- **Right as they are:** `Gains` (goes by `read_at`), `LevelUps`, `ExpProgress` and `RateTracker` (events only), the game state's identity check, `covered`, both kinds of samples, `name_learned`, the host's ages, and the Market Analyzer's
  visits, sales and verdicts (`looked_at`, which goes by `read_at`).
- **`Watcher`** (`host/diagnostics.py`) counts seconds on `state.areas()`, but runs only in `leafpeek run`, which takes no parts.
- **Not changed, Progression Tracker:** it says that the level is not read after 5 seconds in which the EXP was read and the level not. It goes by the areas, so a status bar that is not looked for all that time after one such picture would
  bring the line. Found by reading, not run. The status bar is named whenever it was found, so this should not last 5 seconds; the line goes at the next look.
- **Not changed, Debugger:** it draws the items of a panel that was not looked for as read now, without their age. The spec lets such a value stay visible.

## Test results

- **66 test files** (the engine, state, inputs, status bar, inventory, learning, shops, minimap, descriptions, gain messages, helpers with deaths, host, host process, plugins and the new ones), `-n 2`: **5,863 passed, 43 skipped**.
- **Their timing tests**, in one process: **27 passed**, `test_minimap.py::test_speed` among them, which failed in round 1. The Mac's load was 6 at the end (12 over 5 minutes).
- **Whole pictures give the same as before:** a script outside the repository read 139 generated pictures (all panels, five sizes, black bars, dark ground, doubled, as Chrome sends them), played a story through the engine with learning and kept
  pictures, and fed 400 random runs to the helpers. Its 5.8 million characters of results are identical before and after.
- **The new PNG checks** cost nothing measurable: 24 ms for a halved picture of noise before and after, 4.2 for a black one.
- `check-rules leafpeek/` exits 0; `tcw validate`: 0 errors. Nothing under `leafpeek/platform/` and no dependency changed. No test that is on `main` was edited. The full suite was not run.

## What the spec got wrong

Corrected in `spec/spec.md`:

- **Measurements 2 and 5, section 5:** gain messages were lost over any dark ground behind them, not only in a wholly dark world.
- **Section 5:** it allowed learning item pictures from a part that names a description.
- **Section 3 and criterion 2:** a wrong filter byte and wrong checksums are now refused before the decoder. A wrong checksum of `IEND` was accepted.
- **Section 12 and the risks:** a page can keep the process busy for seconds with one picture.

`docs/design.md`: sections 5.5, 6.3, 7.3 and 8.3.

## Records

None changed. No entry in the release notes: nothing sends parts yet.

## Not checked

A real browser, the owner's kept share, Windows, the full suite.
