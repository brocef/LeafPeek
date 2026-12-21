# Plan: `Font.texts` with bit masks

Only `leafpeek/engine/glyphs.py` and `tests/test_glyphs.py` change, plus one dated sentence in `docs/design.md`. Nothing under
`leafpeek/platform/` changes and no package is added. The tests pass after every step.

The two child items of criterion 7 already exist; implement does not create them.

## Where the scripts live

The comparisons and timings (criteria 1 to 4) use scripts outside the repository, in
`/private/tmp/claude-501/s/188118116391/scratchpad/faster-reading/` (the spec's rule: they read the owner's recordings).

- The spec stage's scripts there may be reused: `perf.py` (the 10 picture sets, `SETS`), `readings_check.py`, `compare_plugin.py`.
- `bits.py` is the prototype. Its idea and bit order may be copied, but **not its cache**: it keys tables by the font's `id`,
  which the spec forbids.
- "Main" means commit 27328a2f, exported once with
  `git -C <worktree> archive 27328a2f leafpeek | tar -x -C <scratchpad>/faster-reading/main-27328a2f`.
  Each script run prints `leafpeek.__file__`, so the round shows which code it read.

## Steps

1. **The reference test, seen passing against today's code.** `tests/test_glyphs.py` gains:
   - `reference_texts(font, ink, start, limit)`: a plain copy of today's `Font.texts` (glyphs.py lines 225-258) inside the test.
   - A helper that calls both and compares results, or the type of error raised.
   - Every written-out rare case of the spec's proof, each as its own test with today's answer written in: the cutoff, overlapping
     letters, the four height cases, `limit=0`, same-key replacement (replaced, and changed in place), letters added and removed
     after a first call, and both converging dead-place inks.
   - The seeded cases: at least 2,000 texts from every font `texts` serves (`names`, `bold12`, `bold14` in each font set),
     from a fixed seed; the same ink with single pixels flipped; with and without `start`; `limit` 0, 1, 2 and `None`.

   Done when: `/Users/brian/Projects/LeafPeek/.venv/bin/pytest tests/test_glyphs.py` passes with `glyphs.py` untouched. Commit.
   The test's run time is noted; if over about 5 seconds, the seeded count is lowered toward 2,000 and no lower.

2. **The change.** `leafpeek/engine/glyphs.py`, `Font.texts` only, as the spec's "How it works":
   - Ink to integer: bit number = column × rows + row. Letters the same way, shifted by `left × rows` when placed.
   - The height rule first: unless every letter in `self.glyphs` has as many rows as the ink, run today's search unchanged
     (kept as a private method, so both paths share one copy).
   - Letter masks: cached by each letter's array shape and bytes (the spec's second way), with order, `before` and `after` read
     from the current `self.glyphs` on each call. No cache keyed by the font, the dictionary, its length or the character.
   - Same checks, in the same order: bounds, `first < left`, fit against the **whole** ink, `after = rest & ~placed`,
     the cutoff on `after` with the floor `max(0, end - 1)`, the first ink column worked out only after the "ink left" check.
   - `dead` keyed by `(pen, rest)`; `found`, `limit` and the starting pens as today; `sorted(set(found))` returned.
   - The optional index by first ink column is **not** built: it needs a timing on a quiet Mac to justify it (at least 1 ms).

   Done when: step 1's tests pass; `draw`, `read` and `lit_from` are unchanged in the diff. Commit.

3. **The three deliberate breaks, each seen failing.** On the working tree only, never committed, one at a time:
   - the cutoff checked on `rest` instead of `after`;
   - the cutoff without its floor at 0;
   - a mask cache keyed by the character alone.

   Done when: each makes at least one test in `tests/test_glyphs.py` fail, and the round names the failing tests for each.
   `git diff` is empty afterwards.

4. **Same lists (criterion 1).** Two runs, both against main's `texts` from the export:
   - The 10 picture sets: every `Font.texts` call compared (adapt `readings_check.py`). Report calls and differences (expected 3,730 and 0).
   - The test files that read text (adapt `compare_plugin.py`): every test file whose name or imports touch `glyphs`,
     `gain_messages`, `shop`, `player_shop`, `inventory`, `descriptions`, `minimap` or `status_bar`. The round lists the files
     chosen, and calls, differences, passed and skipped. Run without parallel workers or with at most 2, since another worker shares the Mac.

5. **Same readings (criterion 2).** On all 627 pictures of the 10 sets, `analyse` with `glyphs.clear_caches()` before each
   picture, main's export against the branch, each in its own process; the dictionaries are saved and compared. Report pictures
   compared and pictures that differ (must be 0).

6. **Checks (criterion 6).** From the worktree: `tests/test_glyphs.py` and the step 4 test files with
   `/Users/brian/Projects/LeafPeek/.venv/bin/pytest`; `/Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek check-rules leafpeek/`;
   `tcw validate`. `git diff --stat 27328a2f -- leafpeek tests` shows only `leafpeek/engine/glyphs.py` and `tests/test_glyphs.py`.

7. **Documentation Sync** (below). Commit.

8. **Implement stops here and reports.** The round so far is written to `implement/round-1.md` and committed: steps 1 to 7,
   and the timing script ready but not run. The report asks the orchestrator to confirm the Mac is quiet (no other agent's build
   or tests, no browser share reading).

9. **The paired timings (criteria 3 and 4), only once the Mac is quiet.** Run by the implementer when told to go on, or by the
   orchestrator. One script in the scratch folder, fixed before any run, as the spec's "How criteria 3 and 4 are timed":
   - 5 pairs per set; each run in a fresh process (`PYTHONPATH` set to the export or the worktree); main first in odd pairs.
   - Warm-up: the first 5 pictures read once, untimed. No cache cleared between pictures. PNG unpacking is done before timing.
   - Criterion 3: the 80 browser player shop pictures, font set `windows`, all built-in extensions. Every pair's ratio below 0.85.
   - Criterion 4: every 10th picture of `gameplay-2026-12-03`, font set `crossover` (as `perf.py`). Median ratio at most 1.03.
   - Reported: `uptime` before and after, every run's mean, every pair's ratio, pass or fail for each criterion.

   If criterion 3 fails, the change is not worth making by the request's own rule: the round says so and the orchestrator decides.

## Documentation Sync

- `docs/design.md` **[Design-Decision]**: section 6.4's paragraph "Every reader runs on every pass" gains one dated sentence:
  on 2026-12-21 the costly panels (player shop, NPC shop) were measured not to repeat pixel for pixel in consecutive pictures,
  so whole-panel reuse was set aside again (this work item).
- No other entry fires: no command, setting, Python name, plugin interface, display, recording rule, table, item picture,
  supported setup or anything a player notices changes. Speed alone is internal; no release note.
- `capabilities.yaml` stays empty, as the spec says.

## Verification

What the tests cannot check, and how the round shows it:

- **Readings on the owner's recordings** (criteria 1 and 2): the scratch scripts' counts, as steps 4 and 5.
- **Speed** (criteria 3 and 4): only on a quiet Mac, as step 9. Windows is not timed (the PC runs the game).
- **The breaks** (criterion 5): the failing test names for each break, as step 3.
- **QA**: the QA plan comment's two scenarios, by the owner at the end.

## Criteria to steps

| Criterion | Steps |
|---|---|
| 1. Same lists | 1, 2, 4 |
| 2. Same readings | 5 |
| 3. Faster on browser shops | 9 |
| 4. Not slower on ordinary play | 9 |
| 5. Breaks fail | 3 |
| 6. Clean checks | 6 |
| 7. Child items | already made at spec |
