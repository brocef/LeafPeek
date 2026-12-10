# Implement round 1: sellers that `with_capital_i` cannot decide are read with l, and unmatched sellers are counted

The first implement round. It answers the plan review comment of 2026-12-10T18:04:51Z: its one edit is made in the spec
(and the plan's wording that repeated it) and listed in the spec under "Changes after plan review 1". No review or qa
round has rejected anything yet.

Nothing is committed. Every script lived in `/private/tmp/claude-501/s/838861347434/scratchpad/unreadable-sellers-impl/`
(the plan's measurement script in `.../scratchpad/unreadable-sellers/`), read the recordings in place, wrote nothing
there, and printed counts only; no title or seller from a recording was printed or written.

## What was done, step by step

0. **Today's readings, before any change.** `baseline.py` hashes (`hashlib.sha256` of the `repr`) `read_window` on every
   frame with a player-shop window in all of `~/LeafPeekData/recordings` (every PNG under it). The old reader was taken
   with `git show HEAD:leafpeek/builtin/player_shop.py` into the scratchpad and imported from there; the script prints
   `leafpeek.__file__` and the reader's file, and they were the repository's `leafpeek/__init__.py` and the scratchpad's
   `old_player_shop.py`. 6,741 frames, 1,393 with the window, seller read in all 1,393.
1. **The plan review edit.** The spec's Problem section and its Design section "The `with_capital_i` refusal" no longer
   say sellers are compared with I and l as one letter. They now say only the own-shop rule (`same_name`) folds them, the
   store (`store.py:159`), `Visits.ended` (`visits.py:183-201`) and `prices.py:46-62` compare exactly (each checked in
   the code), and the real reason no new mixing is added: the reading is fixed by the pixels, capital I and l have the
   same pixels, and `with_capital_i` choosing one spelling already joins such names today. Acceptance criterion 9 (the
   same undecidable seller drawn twice reads the same) was added. The plan's step 1 docstring wording and its
   Documentation Sync wording, which repeated the wrong reason, were corrected, and the new test added to step 1.
2. **Plan step 1: read a seller that `with_capital_i` cannot decide.** Tests first in `tests/test_player_shop.py`:
   `test_a_seller_with_capital_i_cannot_decide_is_read_as_the_font_reads_it` ("Vl", "Ell", "Al9", and "VlP" reads
   "VIP"), `test_the_same_undecidable_seller_drawn_twice_reads_the_same`, and
   `test_a_title_or_row_name_with_capital_i_cannot_decide_stays_unread`. Before the change: 4 failed (the three
   parametrized cases and the drawn-twice test, each reading None), 1 passed (the title test, a guard on behaviour that
   already held). The guard was then shown red against a wrong change (returning the font's text for all text, not only
   centred text) and the right change put back. In `_only`, centred text returns `with_capital_i(raw)` when it decides,
   otherwise `raw`; other text keeps returning `with_capital_i(raw)`. `_only`'s docstring, the `SELLER` comment and the
   module docstring say so. `tests/test_player_shop.py`: 97 passed.
3. **Plan step 2: count sellers matching no single text, apart.** Tests first: `test_a_seller_matching_no_text_is_counted_apart`
   and `test_both_counts_are_logged_in_one_line`, with the window of spec criterion 4 (helper `_unmatched_window`). Before
   the change both failed: `'_Refusals' object has no attribute 'unmatched'`, and the line was the old one (which also
   showed the white-square window reads None). `_Refusals` now has `centring` and `unmatched`, `add(unmatched=False)`,
   and `write_due` writes when either is non-zero, resets both, and logs `player shop: <total> seller name(s) left unread
   (<centring> not centred as the game centres them or holding a space, <unmatched> matching no single text in the names
   font)`. `_only` calls `_refusals.add(unmatched=True)` for centred text when `_text` gives None. The class docstring,
   the `LOG_EVERY` comment and the module docstring name both counts. The two existing refusal tests pass unchanged.
   `tests/test_player_shop.py`: 99 passed, its tests on the owner's recordings included.
4. **Plan step 3: records and Documentation Sync.** `docs/capabilities/reading/player-shops/description.md` says the log
   line also counts, apart, seller names matching no single text, and that a seller's name where I cannot be told from l
   is read with l and always reads the same. Its `tcw-capability.yaml` Gaps add that sentence and say the unmatched
   seller is counted in the log. `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml` Gaps add that a shop
   whose seller cannot be read is not recorded, none was seen in 1,404 frames, and the log counts them. Statuses stay
   Partial. `CLAUDE.md` and `AGENTS.md` declare no documentation entries (`tcw work docs` says the same); `docs/design.md`,
   `README.md` and `docs/recordings.md` say nothing about the seller's I and l or the refusal line: no change.
5. **Readings unchanged.** `baseline.py` run again with the new reader (it printed the repository's `__init__.py` and
   `leafpeek/builtin/player_shop.py`): 1,393 windows, seller read in 1,393, the same frames, 0 hashes differing from the
   old reader's. The plan's `measure.py`, rerun: `read: 1404 frames`, no other reason, 11 sellers, 0 fingerprints shared.

## Test result (run just now, in the foreground)

- `.venv/bin/pytest -q`: `1828 passed, 4 skipped in 350.30s`.
- `.venv/bin/leafpeek check-rules leafpeek/`: `No forbidden names found.`, exit 0.
- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`, exit 0.
- `git diff --stat`: `leafpeek/builtin/player_shop.py`, `tests/test_player_shop.py`, the three files of the two
  capability records, and this item's spec and plan (and this round).

## What the plan or spec got wrong

- The spec's reason the change adds no new mixing of shops (sellers compared with I and l as one letter) was wrong, as
  plan review 1 found; corrected as in step 1 above. The plan repeated it in two places; corrected too.
- The plan's Verification says to run the full suite in the background; it was run in the foreground, as the
  orchestrator asked. No effect on the result.
- The plan gives criterion 6's count as 1,404 frames; that count includes `~/LeafPeekData/debug`. The hash comparison
  here covers `~/LeafPeekData/recordings` only, as asked, which has 1,393 frames with the window. Both are right for what
  they read.
- The module docstring's sentence for step 2 was written in step 1's edit, with the rest of the docstring change; only
  the order differs from the plan.
- Otherwise nothing: the code matched the plan's line references and every step went as written.

## Records changed

- `docs/capabilities/reading/player-shops/description.md` and `tcw-capability.yaml` (Partial, unchanged).
- `docs/capabilities/plugins/market-analyzer/tcw-capability.yaml` (Partial, unchanged).
- No taxonomy change, as `capabilities.yaml` declares.

## Rejections answered

None yet. The plan review comment of 2026-12-10T18:04:51Z is answered by step 1.
