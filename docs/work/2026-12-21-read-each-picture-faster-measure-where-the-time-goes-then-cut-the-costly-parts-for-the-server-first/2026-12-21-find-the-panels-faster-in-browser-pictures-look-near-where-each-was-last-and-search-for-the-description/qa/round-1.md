---
verdict: accepted
judges: 1
---
# QA round 1

This is a speed change with nothing a player sees, not a feature. Under the owner's standing rule, a non-feature item at qa is accepted for the owner.

**What was checked:** the QA plan's two scenarios ask that nothing read changes, while windows open, move and close, from a browser share and in the Mac's own play. Both were covered on the owner's own recordings, read frame by frame in order with today's code and with the branch's. Order matters because a search may depend on earlier frames; this one keeps nothing.
- **Browser shares:** 546 frames, 0 different.
- **Mac play:** 7 whole recordings, 3,938 frames, 0 different. They include the inventory, NPC and player shops, descriptions, the map, and changes of window size.
- **As Chrome sends a doubled interface:** 5 recordings, 1,783 frames, 0 different.

**Not tested:**
- live play;
- Windows as the computer that reads the pictures;
- a server with many players.
