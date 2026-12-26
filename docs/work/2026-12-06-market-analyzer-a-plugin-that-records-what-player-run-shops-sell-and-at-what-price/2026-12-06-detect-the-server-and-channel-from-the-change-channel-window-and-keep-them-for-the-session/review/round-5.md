---
verdict: accepted
judges: 4
---

# Review round 5: part B (26 December 2026)

The orchestrator read the code of the window's reader, the rules and the mends (65bcb003) and accepts part B. They wrote none of it but one number in a test (e47ca6a5). A fresh reviewer read the mends and ended with DONE.

- **No wrong channel** without a stalled browser share: 70,000 made-up evenings of a reviewer's own model, 60,000 of the implementer's after the mends, and about 20,800 runs of the owner's recording with pictures dropped.
- **With shares that stall far more often than real ones:** 66 wrong pictures of 18.6 million.
- **On the Windows PC's recordings** all 11 changes to another map keep a channel put in by hand, the way out of a Free Market room too. Three portals inside one map, four deaths and two changes of character end it. In 4,978 stored pictures no window is seen, and only the map's name under an announcement differs from main.
- **Known limits:** the channel is lost where the game appears later than 2.5 seconds after the characters, now in `docs/compatibility.md` too. A stalled share can give a wrong world, as before this change (the spec's section 9).
- **Not seen yet:** the window on Windows, at 2560 x 1440, in Zenith, and with the mouse on the dark button.

## The full runs at 12f40e18

- **Mac:** 17,827 passed, 1 failed, 257 skipped; timing 152 passed, 2 skipped.
- **Windows:** 17,423 passed, 1 failed, 645 skipped; timing 150 passed, 5 skipped. What needs the Mac's recordings ran on the Mac.
- **The one failure,** the same on both: a test counted seven places on the small page, and the window is the eighth. Mended in e47ca6a5, where its file passes on both computers. Nothing else differs in the code; only documents came after.
