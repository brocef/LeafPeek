---
verdict: accepted
judges: 1
---
# QA round 1: measuring tolerant reading offline

## Scenarios

- **Passed:** the script was run on 5 recordings; the report's table matches its output row by row (also checked by
  the reviewer).
- **Passed:** after the phase fix, the script repairs synthetic doubled pictures of 80 and 81 rows exactly.
- **Passed:** `git diff` shows no change in `leafpeek/` from this item (the changes there belong to the other two
  items).
- **For the owner:** read `docs/findings-browser-pictures.md` when choosing how the server takes pictures.
