---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed:** a read-only agent that did not write the code. It ran three test files (54 passed) and small scripts.

Six findings, all accepted: a flood of clicks kept a plugin from saving; pictures handed over by several threads could get out of order; a small file could hold a huge picture; `send()` could raise something else than `ValueError`;
a plugin's page opened outside its iframe would run as the server's site; half a letter in `data` could stop the whole view. It found nothing that changes `leafpeek run`, and no way for one player's data to reach another.
