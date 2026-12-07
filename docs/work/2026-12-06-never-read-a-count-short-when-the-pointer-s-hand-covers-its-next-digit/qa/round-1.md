---
verdict: accepted
judges: 4
decided-by: Brian Cefali
---

# QA round 1

The project owner decided this at the game on 2026-12-06, after seeing the evidence below. The item covers the Mac; the
browser remainder is its own item.

1. **The inventory, with the pointer moved slowly over the counts.** A watcher read every inventory and shop count from the
   Mac's own capture and from `leafpeek browser-share` at the same time. It only looked, sending nothing to the game. Its
   script is `/private/tmp/claude-501/s/974008623165/scratchpad/live/watch.py`.
   - **Mac capture:** 355 pictures over 90 seconds. The pointer covered counts on 21 items, and each was left unread
     there. Examples: Pumpkin Pie 416, unread 19 times; Pet Food 37, unread 11 times; Mokbi Throwing Stars 700, unread 7
     times. No item was ever read with a count other than its own.
   - **Browser share:** 90 pictures, 16 items covered at times, and the same result.
2. **A shop.** Not run. The owner was confident the shop's counts work: shops read counts with the same `slots.count`, and
   the reviews measured it there.
3. **The pointer away from the counts.** Every count read as before, with no item showing two different counts.

## Verdict

Accepted by the owner.
