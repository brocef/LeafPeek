---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the change and did not write it. No second reviewer.
- **What was looked for.** Whether a line could now be told as an item it is not. Several forms that fit count as one reading only when `items.identify` gives the same item
  for each of them, and it gives none for a shortened form that could be several names. The check for a longer name with a hidden beginning is made for every form
  that fits, not only for the one told.
- **Tests.** Full suite on the Mac on b56c3f6e, with main merged in: 5,544 passed, 117 skipped, none failed. `check-rules` exit 0, `tcw validate` 0 errors.
- **Not run:** Windows, and the 3 tests that need the owner's 240 pictures from Chrome, which are on the Windows PC. All item lines read there had one form that fits, and
  that case is unchanged.

## Findings

None to fix.

## Acceptance criteria

All met, by implement round 1 and the tests, but for the part of criterion 5 that needs the pictures on the Windows PC. The comparison over about 125,000 made lines was made by
the builder and not repeated here.

## Autonomous decisions

- **5 names instead of the 8 in the request.** The shortened forms of Bloody Mantis, Umber Mantis and Dark Seraphis can also be another item, so these three stay unread.
- **A shortened form is told as the whole name** when both fit. It is the same item, and the gains helper told the whole name for a shortened one already.
