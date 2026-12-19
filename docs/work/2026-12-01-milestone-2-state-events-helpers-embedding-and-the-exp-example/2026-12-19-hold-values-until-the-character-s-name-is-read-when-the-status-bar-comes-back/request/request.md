# Hold values until the character's name is read when the status bar comes back

After a change to another character, the status bar may fade in: its numbers can then be read a picture before its name. The values of that
picture enter the old session. They should wait until the name is read, for a short time that has a firm limit.

**This item waits for a recording of a real change of character** (`tasks/character-switch.yaml`). No recording shows one yet, so whether it happens
at all, and for how many pictures, is not known. If the recording shows the name in the first picture back, close this item.

## What is known

- After map changes, the name came one picture late in 2 of 15 returns of the status bar, never two.
- Usually only HP and MP enter the old session: a different level is held until a second picture confirms it. The exception is the same level
  with a little more EXP.
- A first design (wait at most 2 seconds, once until the name is read again) is in the spec of the item below at commit 33b6e298.

## What its two reviews found

- The wait must end by time even while the status bar is away. Otherwise a window over "LV" holds back the map, the inventory and the shops for
  as long as it stays there.
- Dragging a window from "LV" while it still covers the name starts a wait too. That cost was not measured.
- Values read during the wait are lost, and the first gain after it counts as one across a gap (`across_gap`), which the EXP example leaves out
  of its rate.
- Plugins see every value of every panel as not visible, without an event. `docs/plugins.md` would have to say so.
- A smaller rule to compare: skip only the first picture back that has no name, once until the name is read again. It needs no clock and covers
  every late name recorded.
- The rule must also make sense for an extension whose identity value sits in a panel that opens and closes.

## Origin

Split on 2026-12-19 from `2026-12-03-notice-a-quick-change-to-another-character-when-the-name-cannot-be-read`, which tells characters apart by the
folded name and does not wait.

## References

- The spec of that item at commit 33b6e298: the design, the numbers and criteria 13 to 18.
- `tasks/character-switch.yaml`: the recording this item waits for.
