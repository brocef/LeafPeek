# Plan: plugins on Windows keep the OpenBLAS thread limit, on purpose

## Step 1: the test

- Read tests/test_cli_openblas.py and the tests that start a real plugin (tests/plugins/*, tests/test_plugins.py) and choose:
  a real plugin started by the host in a child Python (preferred), or the host's env built as plugins.py:247 builds it.
- A test plugin (tests/plugins/<name>/) that writes `OPENBLAS_NUM_THREADS` where the test reads it, if a real start is chosen.
- The test with the variable unset and set to 4. It passes on its first run (the behaviour exists): break it once (drop the
  variable from the plugin's env) and see it fail, then undo.
- Done when: it passes on Windows; the Mac session runs it too.

## Step 2: the documents

- docs/plugins.md, a section "NumPy's threads" after "Writing one" (goal 2's points).
- design.md section 12, the OpenBLAS sentence: plugins started by `leafpeek run` inherit the limit; `browser-app` and
  `host-process` aren't limited since they run on another computer.
- Done when: both read as the spec says.

## Documentation Sync

CLAUDE.md has no Documentation Sync section; the project declares no `work.documentation`. Documents touched: docs/plugins.md
and design.md section 12, as above. README.md: unchanged (it doesn't describe threads). No capability record changes.

## Verification

The QA plan's scenario: with LeafPeek running on Windows, the built-in plugins' processes each commit tens of MB, not hundreds
(Get-Process); and a scratch plugin printing NumPy's thread count (`threadpoolctl` if present, else the variable) shows 1.
