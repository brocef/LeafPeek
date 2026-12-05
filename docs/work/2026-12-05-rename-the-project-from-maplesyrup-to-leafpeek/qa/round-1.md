---
verdict: accepted
judges: 1
---
# QA round 1: rename to LeafPeek

## Scenarios (the QA plan's)

1. `leafpeek --version` → `leafpeek 0.0.1`; `leafpeek --help` shows `usage: leafpeek`; `.venv/bin/maplesyrup` does
   not exist. Pass.
2. `leafpeek read gains-2560` found the recording in `~/LeafPeekData` and read level 42, EXP 12,071 (3.38%), HP,
   MP, name and job, as before. Pass.
3. `data_folder()` follows `LEAFPEEK_DATA` and ignores `MAPLESYRUP_DATA`. Pass.
4. No mention of the old name or MSy outside this item's folder. Pass.
5. 575 passed, 4 skipped; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` 0 errors. Pass.

Not tested: the GitHub and folder renames (the owner does them) and the game itself (no behaviour changed).
