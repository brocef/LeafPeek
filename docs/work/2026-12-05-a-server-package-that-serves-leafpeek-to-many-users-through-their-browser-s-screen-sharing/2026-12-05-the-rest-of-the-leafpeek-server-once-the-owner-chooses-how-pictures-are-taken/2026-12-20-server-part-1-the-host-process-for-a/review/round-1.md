---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed:** an independent, read-only agent that did not write the code, at d09a5337: NOT DONE. The orchestrator read all the product code, reproduced points 1 to 3, added the second half of point 1, and wrote this round. It wrote none of the code.

**What holds:** the messages and their order, `R`, checking and Start, tracebacks whole on standard error, and today's programs apart from point 1. The refusals in `D` and `E` quote only what was sent, so they need no cleaning.

## What implement must do

1. **A long text freezes the whole process.** The answer to a refused `G` quotes the plugin's name uncut, and all of it is cleaned, in a search that lets no other thread run. A name of 1 MB took 2.3 s, 10 MB 26 s with no view meanwhile; 64 MB is accepted.
   - An unknown plugin is refused with a short, cut text. Only a file's error is cleaned.
   - **Everywhere else too:** no text of unlimited length may reach the cleaning. `Lines.format` cleans a whole message before it cuts it to 2,000 letters, and `for_player` takes any length. Bound the text first, dropping enough at its end that no half of a folder is left, as is done for a plugin's cut lines. Find every way a player's words or a plugin's text get there, tracebacks included.
   - A test: messages of the largest size, of each kind, do not hold up the views.
2. **A known folder gets through after an escaped line break or tab.** In `'x\n/data/17/a'`, written with the backslash, the letter `n` stands before the path. A colour code before a path (`ESC[35m/…`) does the same. This breaks the one promise, step 1. Reproduced in a plugin's log by a real process. `BEFORE` and `_NEXT` get one shared rule for what may stand before a path. `HP/MP` and a known folder's name inside a longer path must stay as they are. `../../Users/name/x` is covered if the same rule does it.
3. **Python's version stays in a plugin's lines** in names such as `<python>/…/x.cpython-314-darwin.so`. The spec says it goes in every line. The system's name in it goes too, or the spec says that it stays.
4. **The operator never learns why a page cannot be read.** Log a warning with the whole error for an `OSError`.
5. **The test of criterion 13 can pass with nothing started.** Add a case in which at least one plugin has started.

**Not asked for:** more forms in step 2. It is a net that promises nothing, and is long enough. If the shared rule lets something there become shorter, good.
