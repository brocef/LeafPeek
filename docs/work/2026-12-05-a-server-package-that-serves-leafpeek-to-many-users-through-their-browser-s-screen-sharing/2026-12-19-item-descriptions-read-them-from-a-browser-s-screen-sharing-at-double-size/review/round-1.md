---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **The orchestrator,** who did not write it, read the spec, all of the code and the tests. No second reviewer.
- **Full test suite** on the Mac at 64b15a8e, with main merged in: 7436 passed, 150 skipped, exit code 0.
- Nothing under `leafpeek/platform/` and no dependency changed.

### The check on the Windows computer

Run by the session on the Windows computer at 64b15a8e, over 534 pairs of a picture shared by Chrome and LeafPeek's own capture of nearly the same moment. Nobody had seen these pictures while the reader was built. The shared ones hold 285 descriptions.

Reader wrong: 0

**97 descriptions stand at the same place in both pictures.** In the rest the mouse had moved. A part that neither picture gives is not counted:

| | Right | Unread | Wrong | More |
|---|---|---|---|---|
| Name | 38 | 1 | 2 | 0 |
| Stats | 71 | 0 | 0 | 0 |
| Enhancements left | 71 | 0 | 0 | 0 |
| Type | 19 | 0 | 0 | 0 |
| Attack speed | 1 | 0 | 0 | 0 |
| Requirements, jobs | 13 each | 0 | 0 | 0 |
| At the edge | 96 | 1 | 0 | 0 |

- **The 2 names are no fault of the reader,** though the command ends with exit code 1 for them: by eye, another item was under the mouse in the capture.
- **All 285 were checked:** 228 agree with a capture up to 3 pairs away in every part that both give. The other 57 were compared with the picture by eye. All are right, and none was found where there is no description.
- **30 descriptions are only in a capture.** For 11 of them the shared picture says that none is open; by eye, none of the 11 shows one.
- **8 shared pictures say "covered":** the hand is at the dot in all 8.
- **A worn item read for the hovered one** did not happen, but the pairs hardly test it: only 2 shared pictures show two boxes. So the 9 forms of the hand were laid around the dot of one of them, not sent through a browser, 1,458 pictures. The worn item came first in none.
- **Own captures:** 2,298 pictures give the same with main at 0dac2106 and with the branch, in every byte of both values.

### The reading time

Measured on the Mac with no tests or agents running, only LeafPeek and the usual programs: main at 0dac2106 and the branch at 64b15a8e in turns, twice each, 20 pictures of each kind read seven times. Median for one picture, the status bar included:

| | Main | Branch |
|---|---|---|
| Browser, a description open | 7.87 and 7.81 ms (nothing read) | 19.46 and 19.30 ms |
| Browser, none open | 7.89 and 7.72 ms | 15.22 and 14.96 ms |
| Own capture, a description open | 5.42 and 5.34 ms | 5.60 and 5.43 ms |
| Own capture, none open | 4.68 and 4.58 ms | 4.69 and 4.61 ms |

The worst single browser picture took 21.8 ms. Own capture differs by no more than two runs of the same code do. The 7 ms that every browser picture now costs are the two searches over the whole picture; accepted, since the player shop reader takes about 37 ms there.

## Findings

None to fix. **Accepted:**

- A picture from a browser takes about 7 ms longer, and 11.5 ms longer with a description open.
- On Windows a name with a "(+N)" is not read, in own capture neither. Its letters are the work of
  2026-12-19-windows-read-the-n-behind-an-improved-item-s-name-so-that-scrolled-pieces-get-their-name.
- Under the pointer's hand `at_edge` can say "free" for a box at the edge, in own capture too (4 of 538 made boxes, 17 of 2,145 from a browser). The numbers were unread each time, so no
  verdict can follow.
- No real picture from Chrome on a Mac, or off the browser's blocks, has been seen.

## Autonomous decisions

- **Option A, all parts in one change:** a copy of the box in exact colours, read by the rules that own capture uses.
- **White's limit in colour went from 32 to 60** while building, and the search for a box with a covered dot got looser limits of its own. Otherwise a worn item could have been read for the hovered one.
- **The letters for "(+N)" are an item of their own,** since own capture lacks them too.
