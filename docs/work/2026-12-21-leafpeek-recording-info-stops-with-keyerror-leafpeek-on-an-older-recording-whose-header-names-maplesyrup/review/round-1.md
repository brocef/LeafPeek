---
verdict: accepted
judges: 1
---
# Review round 1

Reviewed at dcd8b590 against origin/main (db58dd19), by Codex, read-only, separate from the implementer. Its `sandbox: read-only` line was checked and HEAD was unchanged. Codex ended DONE. I verified each finding below.

The full run at dcd8b590 (`tools/test.py`): **8377 passed, 154 skipped**; timing 20 passed, 2 skipped; exit 0.

## Findings
- **Rejected:** `info.py:53` still needs all three of `cut_from`'s keys. No header LeafPeek wrote lacks one: `recording cut` always writes all three (`cutting.py`), and the implementer found that, across the data folder's 86 headers, only the program's key differs. A partial `cut_from` is hypothetical.
- **Not filed:**
  - **An empty recording file** raises `IndexError` at `info.py:29`. Recording writes the header first, so no tool makes such a file. This is outside the item, which is about older headers. It is not worth an item until one is seen.
  - **Incomplete body entries.** Same reason: no recording has them.
- **Confirmed:**
  - A first line that is not a header prints an error, with no traceback.
  - The four new tests build everything under `tmp_path`.
  - Both maplesyrup tests would catch a wrong program name.

## Checks
- check-rules exits 0, and `tcw validate` is clean.
- The platform and dependency diff is empty.
