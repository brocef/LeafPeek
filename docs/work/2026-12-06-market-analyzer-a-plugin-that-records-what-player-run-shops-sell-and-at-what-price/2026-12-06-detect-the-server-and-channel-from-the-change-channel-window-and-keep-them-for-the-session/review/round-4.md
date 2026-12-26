---
verdict: rejected
judges: 3
---

# Review round 4: part B, after `implement/round-4-part-b.md` (25 December 2026)

The orchestrator did not accept the change until these were mended. The findings come from two reviews of a3728170 and a trial on Windows. This lists them as the orchestrator passed them on, and what `implement/round-4.md` did with each. It was written by the agent that made the changes, so it is no review of them. The verdict is the orchestrator's.

| # | Finding | Checked | What came of it |
|---|---|---|---|
| 1 | On 28, with 18 clicked and the mouse back over 28: if the game lightens the dark button, 18 is read | Right, in made windows | Without a dark button all 39 others must be plain. A channel read before stays |
| 2 | A share that sends its last picture again during the login keeps a channel for as long as it stalls | Right: 10,474 wrong pictures in 120,000 evenings with many stalls | More than 1.75 seconds without a new picture end the channel and the ring, not the world. 66 are left |
| 3 | `since` is too early when the window contradicts a known channel | Right | It is the time of that picture then, also when the world is contradicted |
| 4 | A fade that has just begun loses the map's name, and with it the channel on the way out of a Free Market room | Right by a made-up case. The recording is on the Windows PC only | A name read in the bright look at most 0.5 seconds before counts, and is never handed on further |
| 5 | With the status bar covered from the login on, the channel stayed for 60 seconds | Right | It ends 2.5 seconds after the last screen before play. Two lines and a clock |
| 6 | A white cover on the bottom rows makes fading pictures count as bright | Right, by reading | A known limit (the spec's section 15) |
| 7 | Rules without a failing test: two dark buttons; two windows; a window that replaces another known world; `twice=browser`; a repeated picture in the engine; the parts of the player's own shop; `channel is null`; `since` in the event of a loss | Not looked into one by one | A test each. Each rule was then broken, and a test failed |
| 8 | Portals inside one map do turn the screen dark; a death can lead back to the same town; an announcement's text over the "WORLD" button hides the title | From the recordings on Windows, not seen here | The spec, the design and the compatibility page say so |
| 9 | A browser's picture takes about 3 ms longer on Windows, for the title's search | On the Mac the search takes 1.1 ms | A first test of 0.2 ms spares it in 92 of 100 pictures |
