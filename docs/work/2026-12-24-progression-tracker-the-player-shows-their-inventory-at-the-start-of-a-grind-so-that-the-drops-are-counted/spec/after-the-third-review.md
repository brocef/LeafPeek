# After the third review: what changes before building

A fresh reviewer read the rewritten spec, plan and model (56dc8b80) on 2026-12-24, and the session on the Windows PC checked the findings. The orchestrator settles them as below. Whoever builds puts them into spec, plan and model first, and removes this file.

## Before building

1. **Forgetting belongs to the Pause button,** not to `Session.pause`: `Tracker.end()` calls that too, and the bag shown after End would be a first look. The model gets the end of a session as the program does it.
2. **Joining stays, as the last step,** and asks for 3 *different* names in common. The offset, once known for a tab, is kept for the session and must fit again. The search goes into the model, which joined at a known offset until now.
3. **A thing whose count was seen to fall** (`unsure` in the model) takes the larger of messages and rise, says "at least" and has no mark. So handing in 50 does not hide 20 drops that were told. Everything else follows the bag, up or down, as the owner decided. The scene "handed in or thrown away" goes into the spec's table.
4. **A shop counts as open** while its area has an entry in `state.areas`, and for 5 seconds after it was last seen. A covered coin looks like a closed shop.
5. **The mark "(checked in your bag)":**
   - Never on equipment. And a piece is no gain when another piece left the tab in the same look: it was put on or taken off.
   - Not for an item whose tab changed while its first look settled.
   - What is lost and gained between two looks cannot be told apart. README says that the mark speaks of the difference in the bag.

## While building

6. Covered places of an item whose count changed are forgotten too (`rule.py`, lines 39 to 41; the plan's text left it out).
7. Another character in the 60 seconds after End ends the wait before anything of it counts.
8. A gain that was told between the looks at a tab's top and end counts once.
9. **"used or gone"** in place of "used": potions can be stored or thrown away. `Blue Potion: at least 12 gained, at least 50 used or gone`.
10. The line at End names only the tabs that it waits for.
11. The spec's table says what it takes for granted: the bag shown at Start and End, no hunt before the first show. It gets the rows "never shown at Start" (13% right) and "one picture a second" (86%).
12. `session.items` stays readable as a dict (`tests/test_progression_tracker.py`, line 416).
13. The model gets equipment that is put on, and scroll positions in the middle.
