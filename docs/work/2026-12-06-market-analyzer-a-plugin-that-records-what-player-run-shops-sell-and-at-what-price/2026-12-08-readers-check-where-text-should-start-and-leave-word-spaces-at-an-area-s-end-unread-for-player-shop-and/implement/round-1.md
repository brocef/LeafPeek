# Implement round 1: readers check where text should start, and leave word spaces at an area's end unread

The first implement round. It answers the plan review comment of 2026-12-10T15:52:08Z: its seven edits are made in the
spec and plan and listed in each under "Changes after plan review 1". No review or qa round has rejected anything yet.

Nothing is committed. Every script lived in the scratchpad and printed counts only; no title, seller or item name was
printed or written.

## What was done, step by step

1. **Today's readings.** A scratchpad script hashed (`hashlib.sha256` of the `repr`) `read_window` on every frame with the
   window in the twelve `capture-20261208-*` captures, `m0-p2-1366-sharp`, `m0-p2-dell-2`, `m0-p2-dell`, `m0-p2-settings`,
   `m0-p2-sizes` and `m1-p1-live` (1,393 frames; `own-shop-open` has none), and `gain_lines` with `gain_unread` on every
   frame of the seven gain recordings (2,737 frames, 377 item lines). The old modules came from `git show HEAD:` into the
   scratchpad, never `git stash`.
2. **Asserts that do not print names.** Besides the lines the plan named, pytest prints an object when an assert reads an
   attribute of it (checked with a small test), so every `assert shop.x ...` on a real reading also printed the whole
   `PlayerShop`. Those (rows, scroll-bar and empty-row tests) now take the values out first.
3. **Split out with no change.** `_text` gives `(raw, start)`, `_only` takes `start`, `_title` and `_seller` are separate,
   and a local `_advance` measures a text's advance (`player_shop.py` had no such function; it does not import
   `gain_messages`' private one). All 1,393 hashes the same.
4. **The title's start.** `TITLE_PEN = 2`. New tests: a drawn title at `TITLE_PEN` reads and one column either side does
   not; white over the line's first 1-199 columns gives the true title or None; drawn titles whose line end falls on each
   blank column of a normal space (5) and of the space after a "1" (7) give None, one stopping just before the last
   `TITLE_END` columns reads; a real title moved one column right gives None. Before the code: 8 failed (the three real
   titles moved one column, the drawn start test, the four white-cover tests). The drawn cut-off tests passed before: they
   guard the end rule, as criterion 7 says. All hashes the same after.
5. **The seller.** Centred at `(85 - advance) // 2` with no space; a seller refused only by those checks is counted and
   logged on the `leafpeek` logger at most once a minute, with the count only. New tests: drawn names of each advance
   20-80 read centred and not one column off; a two-word name is not read; drawn names reaching box column 1 or 83 are
   not read and ones reaching 2 or 82 are; real sellers moved one column are not read; the blue cover sweep (every start
   column, widths 1-30, about 1.4 s a capture, so every column is tested); the count and log test. Before the code the
   centring, real-seller, blue-cover (422 / 392 / 385 / 355 wrong) and log tests failed. The drawn end test is a guard
   (the old end check already refused ink in the first or last two columns); its first run failed only on a range that
   drew names starting left of the box, fixed to advances up to 85. All hashes the same after.
6. **Gain messages.** `_first_column` gives None when the area's edge comes before 8 empty columns; `_item` then tries the
   next colour and strength. The test helper `write` uses `gain_messages._advance` (line 112) instead of
   its own sum, and draws lines wider than the area on a wider strip.
   New tests: a long line with the area's edge on each of the 5 blank columns of a word space is not read (old code read
   the last words as the name); first ink at area column 7 is not read, at 8 and 60 it is. Both failed before the
   change (the 7 case and the long line). All 2,737 gain hashes the same after.
7. **Sweeps** (`OWN_SHOP`, `-123000`, `-123008`, `-132223`), wrong readings, old code then new:
   - seller, 2,550 covers each: 422 / 392 / 385 / 355 wrong before, 0 / 0 / 0 / 0 after (the no-space rule of edit 3 is
     enough);
   - title, 199 covers each: 7 / 25 / 65 / 75 wrong before, 0 / 0 / 0 / 0 after.
8. **Records.** Below.

## Test result (run just now)

- `.venv/bin/pytest -q`: 1805 passed, 4 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- Step 2 missed that pytest prints the object an asserted attribute comes from, so far more asserts printed a seller than
  the five it named. Fixed across the file.
- Step 6's long-line test, as written, varied the line's first word; that cannot bring a word space to the area's edge,
  since the cut is a fixed distance from the line's end. The test lengthens the words after the space instead.
- Plan review edit 7 is about step 6 only (confirmed by the orchestrator). Its first wording in the spec and plan had
  `player_shop` import `gain_messages._advance`; that is undone: `player_shop.py` keeps a local `_advance`, as the spec's
  Design said, and the gain tests use `gain_messages._advance`. Every gain-message line position in the spec, plan,
  records, docstring and design section 8.4 is now the column of the line's first ink. `TITLE_PEN` stays the column where
  the first letter's space begins (2).
- The shared scratchpad already held another agent's `old/` folder with a whole `leafpeek` copy; the first baseline run
  imported from it and was redone from a folder of this item's own.

## Records changed

- `docs/capabilities/reading/player-shops/description.md` and `tcw-capability.yaml` (Gaps: the remaining
  background-colour cases, the five-name centring measurement, a space before a character the font lacks).
- `docs/capabilities/helpers/gain-messages/tcw-capability.yaml` (Gaps: item lines starting within 8 columns of the edge).
- `docs/design.md` section 8.4, one sentence. Documentation Sync: neither `AGENTS.md` nor `CLAUDE.md` declares entries,
  and `tcw work docs` lists none.
