---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the orchestrator, who wrote none of the code, read the whole product change against the spec: one constant and two changed lines. No second reviewer read it.

## Checks run

- Full run at 844709b2, main included (`tools/test.py`): 9452 passed, 154 skipped;78 passed, 2 skipped; exit 0.
- `leafpeek/platform/` and the dependencies: no difference to main.
- By the worker, not run again here: the `shop` value of all 7,078 real pictures is the same before and after, with 7,228 rows read.

## The condition for merging: LeafPeek's own capture on Windows

The Windows session compared main (52733c6a) and this branch over 2,868 pictures on the owner's PC. **Only one shows an NPC shop.** All 19 lines that could be measured begin at column 1, 9 of its 12 rows are read in both trees, and the checksums are the same. It is probably from the same visit as the five rows kept in the repository.

That is weak support, and it is accepted for these reasons:

- a line that began elsewhere would go unread, never wrong;
- plain and rechargeable rows are among the nine;
- player shops begin at the same column on Windows as on the Mac, in 909 frames.

**Not measured on Windows:** a chosen row, of either colour. The owner is asked to look when they are next at an NPC shop.

## Criteria

All eight are met: 1 to 4 by the new tests, which failed before; 5 by the comparison; 6 by the full run; 7 and 8 by reading. The rule grew by one check in building: a text that begins with spaces is refused, since spaces could explain a hidden beginning.

**Left open, as the spec says:** an 8 that becomes a 3, the hidden end of a name, and the mesos totals.

**Capabilities:** the gaps of `reading/shops` say what the code does.
