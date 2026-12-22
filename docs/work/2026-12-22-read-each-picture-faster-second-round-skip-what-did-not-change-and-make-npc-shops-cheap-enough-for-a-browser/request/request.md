**The owner, 2026-12-22:** "with performance improvements to the core analysis logic, we could get it working" (reading the game in the player's browser), and this work is to come **immediately after the current work**.

**Why now.** The first measurement in a browser (Pyodide, on the owner's fast Mac) reads the same values, but takes about twice the desktop's time: status bar only 48 to 63 ms a picture, description 106, player shop 118, inventory 143, NPC shop 230. An ordinary laptop is slower. Every gain also helps LeafPeek on the desktop.

**What to weigh, in this order**
1. **Skip what did not change** since the last picture, area by area. It was idea 2 of the first round and was never built. In play most of the interface stays the same. Care: fading messages, and rules that count pictures.
2. **NPC shops,** the slowest screen.
3. **The other costly steps** that the browser measurement ranks.
4. **A small compiled helper** for one or two steps, only if the others are not enough. It would be a new dependency or build step, so the owner decides.

**Constraints:** what is read stays exactly the same, compared on the kept pictures. Each change states its measured gain, in the browser and on the desktop; one that gains too little is not made. No change under `leafpeek/platform/`.

**Starts when** the browser measurement is done; its findings give the ranking and the goal for a slower computer.

**References**
- The first round, completed 2026-12-21: `leafpeek.work/2026-12-21-read-each-picture-faster-measure-where-the-time-goes-then-cut-the-costly-parts-for-the-server-first` (browser shop pictures 20% faster, ordinary play 26%).
- The measurement: `2026-12-22-could-the-player-s-browser-read-the`, under the server item.
