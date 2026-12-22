---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the orchestrator, who wrote none of the code, read the whole change against the narrowed spec. An independent reviewer found the hole at the spec's review and proposed closer limits; no second reviewer read the code.

## Checks run

- Full run at fccda6c9, main included (`tools/test.py`): 8648 passed, 154 skipped; timing 23 passed, 2 skipped; exit 0.
- `leafpeek/platform/` and the dependencies: no difference to main.
- By the worker, not run again here: the 495 real browser pictures read as before (479 sellers, 490 titles, 1,701 rows), and the 31,700 made strips.

## What was found

- **The two decided points are met.** The closer limits apply to the seller's box in a browser's pictures only. The records say that a covered name is not read, and how often that was.
- **Not closed to the last strip:** 3 of 31,700 made strips still give another name (116 before), all at starts that are off. Accepted: every real picture so far is lined up, and closer limits leave true names unread at the other starts.
- **A small room left at starts that are off:** 0.8 in brightness and 1 in colour for the blue, on imitated pictures. If a real picture goes beyond, a seller is left unread, not misread.
- **Found, for an item of its own:** a pale strip can hide a price line's first digits.

**Not checked:** a real Chrome on a Mac.

**Capabilities:** the gaps of `reading/player-shops` and `plugins/market-analyzer` say what the code does.
