---
verdict: accepted
judges: 3
---

# QA round 1

Run on 2026-12-05 on the owner's Mac, Chrome 158, NV12 pictures (BT.709 limited range), against implement round 3.

1. **Browser check, double size** (2560 x 1440, interface at double size, 40 pictures, folder
   `~/LeafPeekData/browser-check/20261205-211038`): double size recognised in 40 of 40. Level 44, EXP 232,836
   (54.37%), HP 1447/1447, MP 1191/1191, SarahShahi and Bandit read in every picture; each of the nine kept pictures
   was checked one by one. Passed.
2. **Inventory and shop, measured, not promised:** the inventory was open for the whole run and a shop for most of
   it.
   - The inventory window was found and its mesos read (1,419,869) in every picture.
   - Every slot counted as filled, though 2 of the 30 are empty: the check reported "30 items". Item names are
     left out of the check, since only the learner names items, so it says "0 of 30 named" whatever happens.
   - The shop was never found: "not open" in all 40. Its reader finds the coin and compares text and background
     colours exactly (`leafpeek/builtin/shop.py`), and a browser's pictures never keep exact colours.
   - Both are filed as their own item under the epic.
3. **The owner's five pictures from 17:07**, read again: every value right in all five. Passed.
4. **Mac capture**, `leafpeek read --duration 5`: level 44, EXP 232,836 (54.37%), HP 1447/1447, MP 1046/1191,
   SarahShahi, Bandit, as before. Passed.

Found on the way, outside this item: an earlier run the same evening had the game in a 1366 x 768 window (normal-size
interface). Nothing on the status bar was read from Chrome's pictures. The test simulation shows the same failure
with its noise off, so the colour shared per 2 x 2 block alone causes it. Filed as "Read a normal-size interface from a
browser's screen sharing".
