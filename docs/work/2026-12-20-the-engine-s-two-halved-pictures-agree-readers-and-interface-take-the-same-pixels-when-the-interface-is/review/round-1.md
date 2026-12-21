---
verdict: accepted
judges: 1
---
# Review round 1

Reviewed at 1d9c30d6 against origin/main (96dd617e) by Codex, read-only, separate from the implementer. Its `sandbox: read-only` line was checked and HEAD was unchanged. Codex ended DONE, with no defects. I verified its answers in the code.

The full run at 1d9c30d6 (`tools/test.py`): **8378 passed, 154 skipped**; timing 20 passed, 2 skipped; exit 0.

## Confirmed
- **The grids agree.** When `exact` is True, `down` and `across` are 0. Only the near-copy path changes them, and it runs only at scale 1, where `exact` is False. So `interface()` takes the same grid as the readers' `pixels[::2, ::2]`.
- **`exact` is never lost.** `_analyse` is the only place a `ReadArea` is built, and `exact` is appended after the existing arguments. Learning's `replace(area, down=0, across=0)` keeps it. `areas_for_plugins` copies only the plugin `Area` fields.
- **No caller is affected.** None of `interface()`'s callers writes to the result or depends on it being a new array. The dtype stays `uint8`.
- **The new test proves the change.** It puts pixels that are not exact copies into a reader's patch on a picture that passes `_scale`, so the test would fail if `interface()` still averaged. The worker saw it fail before the fix.

## Findings
None.

## Needs a separate change
The worker noticed that `tools/learn_pictures.py:39` halves any frame 1440 or more pixels tall without calling `_scale`. It is outside this item; see the QA round.
