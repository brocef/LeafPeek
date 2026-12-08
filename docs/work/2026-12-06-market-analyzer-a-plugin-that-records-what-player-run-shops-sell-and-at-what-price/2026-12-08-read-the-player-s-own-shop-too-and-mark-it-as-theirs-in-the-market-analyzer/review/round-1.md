---
verdict: rejected
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Player-shop, Market Analyzer and Debugger tests 85 passed; check-rules and
tcw validate clean; criteria 1 to 8 met as written. Over all 6,741 recorded frames the coin is found only on player-shop
windows. The page still puts players' text in with textContent. Earlier guarantees (sold-row rule, JOIN and LONGEST,
leave_out) hold.

Belongs to this change:
1. (Rejecting.) A character name with a capital I or a lowercase l is never read by the status bar ("ambiguous"), so the
   mark is always unknown for such characters and the cue never shows; the capability gap, the spec's risks and the QA
   note say they are marked as another's shop. Decision (orchestrator, as the plain default; the owner's own name has
   neither letter): compare with I and l taken as the same letter, so such names are marked too.
2. Two processes opening a not-yet-upgraded database at once: one fails with "duplicate column name: own".
3. While the status bar is hidden the overlay says "Your shop" (last known name) and the Debugger does not.

Needs a separate change: an own shop left open is one endless visit that gathers stale rows and records no sales (new
item); the scroll bar's "an empty row means the whole list fits" rule gave first-row-visible True on a list scrolled to
its end showing four rows (m0-p2-dell-2-2026-12-03 frame 304; new item); trade windows, storage and the own shop's setup
state have never been captured.
