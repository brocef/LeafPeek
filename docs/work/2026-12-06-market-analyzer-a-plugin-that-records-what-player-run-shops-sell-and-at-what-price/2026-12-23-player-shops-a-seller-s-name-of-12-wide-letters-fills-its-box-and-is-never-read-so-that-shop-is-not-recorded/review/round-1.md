---
verdict: accepted
judges: 1
---

# Review round 1

Codex had reached its limit, so a second reviewer agent took its place, as the owner allowed on 23 December 2026.

| Reviewer | What it read | Result |
|---|---|---|
| The orchestrator | e6369a18, and the mends up to 114b9e7c | The rule is right |
| A reviewer agent, new to it | e6369a18, with thousands of made-up names in both letter sets | One finding before the merge, the rest small |

## The finding before the merge

**The check of 12 letters counted signs too.** A name that the game had shortened to 9 letters and "..." would have been stored as a seller: all 973 made-up ones that fill the box were read. Whether the game shortens sellers' names is not known. **Mended:** at an edge all 12 must be letters or digits, and a name that ends in ".." is not read anywhere in the box. None of the 704 sellers read in stored pictures holds a sign.

## What rests on no source

That a character's name has at most 12 letters. A search on 23 December 2026 found no page that says it for Classic World. The centre and the empty last column guard the name as well, and a longer one would stay unread.

## Tests

| | Mac, a77f2cd0 | Windows, 114b9e7c |
|---|---|---|
| Python | 12,531 passed, 157 skipped | 12,193 passed, 479 skipped |
| Timing, alone | 141 passed, 2 skipped | 139 passed, 5 skipped |

Merged into `main` on 23 December 2026. Online at the official site since 23 December 2026, 23:29 EST (a1cd146f).
