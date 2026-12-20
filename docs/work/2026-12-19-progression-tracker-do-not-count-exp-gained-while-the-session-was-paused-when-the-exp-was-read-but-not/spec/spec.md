# Spec: leave out EXP gained in a pause when the EXP was read but not accepted before the click

## Capability changes

None. The Progression Tracker's record says nothing that becomes untrue: a session counts what was gained in it.

## Problem

On Start and Resume the tracker notes whether the EXP is `visible` (`Tracker.rows` in
`leafpeek/plugins/progression_tracker/main.py`). `Session.add` then leaves out the next gain only if the EXP was not visible **and** the
gain crosses a gap. Both conditions are wrong:

- `visible` is also true for a reading that is held back or not judged (design 7.3).
- `across_gap` is true only after more than 1 second without a judged reading. A level-up with everything read is held back for one
  picture and crosses no gap. With Resume pressed in that moment, 3,669 EXP is counted instead of 8.

The request's two sequences give 5,669 and 410 EXP.

## Goals

- A gain counted from an EXP that was old at the click is left out whole, with or without a gap.
- Every later gain counts in full, and so does the first one when the EXP was up to date at the click.

## Non-goals

- Dividing a gain into the parts before and after the click. The tracker is not told the readings that were not accepted.
- Mesos and items, which come from the gain messages. The implement round says what was found.
- Any change to the game state, the EXP helper or the host.

## Design

**Old at the click.** The accepted EXP is old when its `read_at` is before `state.picture_time`. Without a `picture_time` it is old when
it is not `visible`, the Debugger's rule: when no picture arrives nothing is visible, and an older LeafPeek sends no such time.
No accepted EXP is not an old one, since the first EXP accepted is no gain.

**The next gain is counted from that EXP**, so it is left out. This stops being so when one of these comes first:

- A later state has the same EXP with a later `read_at`. Nothing was gained before that reading.
- A new stint starts, which has a first EXP of its own. The tracker now asks for `stint_started`.

**A different EXP in a later state decides nothing.** A state can arrive before the event of the gain it already contains.

**An event from between the last state and the click** is not counted, as before, but it does move the starting point: the gain after it
counts.

## Acceptance criteria

Through the real `GameState`, EXP helper and tracker, unless said otherwise:

1. The request's first sequence gives 100 EXP, counted from 2,000, the first EXP accepted after the click. The second gives 10.
2. A level-up, and a death, held back at the click without a gap are left out; a small gain after them counts.
3. With an up-to-date EXP, a click between two pictures counts the very next gain in full, for Start and Resume. So do a level-up and a
   death right after Resume.
4. Start before any EXP was accepted counts the first gain, also across a gap.
5. An old EXP read again unchanged after the click counts the next gain, also across a gap. So does a new stint.
6. The order of states and events does not matter: an event that arrives after the click, or after the state that contains its gain.
7. Without `picture_time`, an EXP that is not visible is old, and a visible one is not.

## Risks

- Part of a left-out gain can have come after the click: what was gained until the first EXP is accepted.
- The EXP covered for less than a second at the click now leaves out the next gain, unless it is first read again unchanged. Before, that
  gain was counted, though it could have begun before the click.

## QA plan (for the orchestrator to post)

- Pause, cover the level badge with the mouse pointer, level up, and press Resume before the bar reaches 0.5%. Expected: the EXP of the
  level-up is not added; EXP gained after the red line goes away is.
- Pause and resume during ordinary hunting. Expected: every gain after Resume is added.
- Not tested in the running game by the agent that built this.
