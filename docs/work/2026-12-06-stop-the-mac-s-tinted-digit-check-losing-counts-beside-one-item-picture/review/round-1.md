---
verdict: accepted
judges: 1
---

# Review round 1: clear a kept item picture's recorded count before a test draws a count over it

**Who reviewed:** two read-only reviewers that did not write the code, each checking against the code and running the tests:
the Windows session's reviewer (which had measured the plan) and an independent adversarial reviewer on the Mac (standing in
for Codex, which had reached its usage limit). Both say merge.

## What was checked

- `tests/kept_pictures.py` marks only pixels in rows 18 to 30, at the two count heights; `cleared()` changes no pixel outside
  that mask in any of the 100 pictures; `kept()` reads the picture each time and returns a copy, so no test can change another's.
- `with_items` always draws over the cleared picture; `test_cooldown` still reads the raw pictures with their counts, on purpose,
  and passes; `test_browser_like` compares only the fingerprint area, so clearing makes no difference there.
- The replaced Pumpkin Piece picture has the same size and fingerprint (67a0fe77a4d94b64); its 32 changed pixels are all in
  rows 21 to 31, columns 0 to 3, outside the fingerprint area, so the game's own reading is unchanged.
- `test_items.py` reads counts 1 to 99, 100, 589 and 999 over every picture; only Torn Ledger Pages' three-digit counts are
  refused, and are pinned, with their own item filed. Without the clearing, 28 items fail; without the new picture, both new
  tests fail. The count test takes about 3.5 seconds.
- Suites: Mac 2408 passed, 45 skipped; Windows 2190 passed, 246 skipped. No commit message carries a co-authoring line.

## Notes left for later (not blocking)

- `tests/test_browser_like.py:23` keeps its own uncleared lookup of kept pictures, which repeats `kept_pictures`' lookup.
  Harmless (it compares only the fingerprint area); it could share a raw lookup.

## Verdict

Accepted.
