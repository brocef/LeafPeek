---
verdict: accepted
judges: 1
---

# Review, round 1

## Who reviewed

- **Codex** (read-only, `sandbox: read-only` in its log; HEAD and status the same before and after), on the change
  `55a419fd..f1af61ad` to `leafpeek/engine/glyphs.py` and `tests/test_glyphs.py`, with five numbered questions. Its answer: DONE.
- **The orchestrator**, who did not write the code, read the diff line by line against the old search (`_texts_with_arrays`).

## Findings

- **Accepted and fixed (0314a147):** a letter with a huge positive `after` made the new cutoff shift `1 << (1 << 100)` and raise
  `OverflowError`, where the old slice clips to the ink's width and returns `["A"]`. The cutoff column is now
  `min(max(0, end - 1), width)`, and `test_texts_a_letter_whose_space_after_is_huge_is_still_read` was seen failing first
  (`assert <class 'OverflowError'> == ['A']`) and passing after.
- **Rejected:** a letter's array changed by another thread while `_letter_bits` reads it could leave a wrong mask in the shared
  cache. No code changes a font while it is read: the two that change letters do so once, right after loading and before any
  reading (`leafpeek/builtin/gain_messages.py:77-78`, `leafpeek/builtin/descriptions.py:117`). The old code would also read a
  half-changed letter in that case.
- Codex found no defect in the bit order (`_bits`, slices and 0-column letters included), the fallback order, key collisions,
  clearing, or the reference copy and its rare cases.

## Checks run just now (0314a147, main at 206df0a4 merged in)

- `tools/test.py -q -rf`: 8,328 passed, 154 skipped in 195.18 s; timing pass 20 passed, 2 skipped; exit code 0, no FAILED or
  ERROR lines. (The commit before the fix, 8740a881: 8,327 passed, 154 skipped, exit 0.)
- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `git diff --stat 27328a2f HEAD -- leafpeek tests`: only `leafpeek/engine/glyphs.py` and `tests/test_glyphs.py`.
- The platform check (`git diff --stat origin/main...HEAD -- leafpeek/platform pyproject.toml package.json web/library/package.json`): empty.

## Acceptance criteria

1. **Same lists: met.** Implement round 1: 4,303 calls on the 10 picture sets and 206,836 calls in 75 test files, each compared
   with main's `texts` from the export at 27328a2f, 0 different. More than the spec's 3,730 calls and 35 files: the run began
   with empty caches, and the 35 files were never recorded, so the plan's rule chose 75 (listed in the round).
2. **Same readings: met.** 627 pictures, 12,540 readings compared with caches cleared before each picture, 0 differ.
3. **Faster on browser shops: met.** Five alternating pairs (implement round 1, step 9): ratios 0.790, 0.794, 0.797, 0.793, 0.801;
   every one below 0.85. One condition was not as written: LeafPeek's `browser-app` kept reading the Windows share during the
   timing (it must stay running for the owner). It does not change the verdict: main and the branch alternated in every pair
   under the same load, and the five ratios lie within 0.011 of each other, far below 0.85.
4. **Not slower on ordinary play: met.** Median ratio 0.736 (26% faster), against at most 1.03. The same note as 3.
5. **The new test fails when broken on purpose: met.** Implement round 1: the cutoff checked on `rest` failed 15 tests, the cutoff
   without its floor failed 1, a cache keyed by the character failed 16 (2 when kept on each font); the review's own fix added a
   fourth case, seen failing.
6. **Clean checks: met** (above).
7. **Child items: met.** Both exist under this item: `2026-12-21-find-the-panels-faster-in-browser-pictures-look-near-where-each-was-last-and-search-for-the-description`
   and `2026-12-21-find-the-pointer-s-hand-faster-in-browser-pictures`, each with its measured saving.

## Records

`capabilities.yaml` declares no changes, and none is due: only the speed changes, and no capability states a reading time.
