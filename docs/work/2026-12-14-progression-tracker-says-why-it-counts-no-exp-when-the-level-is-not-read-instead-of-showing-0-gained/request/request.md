# Progression Tracker says why it counts no EXP when the level is not read

The owner is away; this request is written from the evidence below. Each assumption is marked **(assumption)**.

## What and why

On the Windows PC on 2026-12-14 the owner saw the Progression Tracker show no EXP gained while playing, although the EXP
itself read correctly (257,321 rising to 297,903). The panel said "EXP gained 0", with no reason. The cause was that the
level badge never read: the stored level digits were 0 to 6 only and the character was level 47, then 48. That cause is
fixed separately (the level-digits item, digits 7 and 8, at qa since commit 9dc61ec).

EXP is counted only from changes that include the level, so that a level-up nobody saw is not taken for EXP lost (both
sessions agreed, 2026-12-14). That rule stays. What is wrong is that the panel gives no sign of it: a 0, or a number that
stops rising, looks like nothing was gained, and the player cannot tell LeafPeek's failure from a slow session.

The same thing will happen again for any other reason the level does not read: a digit not learned yet (the 9 has never been
seen), a new way the game draws the badge, or the mouse pointer resting on it. A read-only replay through the real game state
(2026-12-14) shows the panel today, with the level unread from the start and the EXP rising: "EXP gained 0", "EXP per hour
-", "time to level -", and nothing else.

What is asked: while the tracker cannot count EXP because the level is not read, the panel says so, in plain short words,
rather than showing a 0 or a stalled number as if it were the truth. The Mac session suggested "EXP gained: level not read (a
digit is not learned yet)"; the exact wording is for spec to settle **(assumption: the owner left the wording to the
sessions, asking only that it be plain and short)**.

## Product changes

- Changes: the Progression Tracker's panel tells the player when EXP is not being counted because the level is not read.
- Nothing is added or removed otherwise. The EXP count itself, the saved sessions and what other programs receive stay as
  they are **(assumption: the owner wants the reason shown, not a different count)**.

## Out of scope

- Counting EXP without the level. Not safe (a level-up that cannot be seen looks like EXP lost).
- Teaching LeafPeek new level digits: the level-digits item, and docs/recordings.md "A new level digit" for later digits.
- Other reasons EXP is not counted: the status bar out of sight or covered, the game window gone or minimised, or a level-up
  whose EXP cannot be worked out (already listed as a gap of the capability) **(assumption: the item is about the level not
  being read, for whatever cause, not every reason the count can stop)**.
- The other plugins and the overlay.

## Constraints

- Read-only, as always: the reason comes from what LeafPeek already reads from the screen.
- Plain, short wording that fits the panel's narrow lines.
- A moment of the mouse pointer on the badge must not make the panel flicker; the message is for a lasting failure
  **(assumption, from how the recording of a new level digit already waits 5 seconds before it counts the level as unread)**.
- No change to the saved session format (`sessions.jsonl`, `current.json`).

## References

- `leafpeek/plugins/progression_tracker/main.py` (`Tracker.rows`): where the panel's EXP lines are drawn.
- `leafpeek/helpers/exp.py` (`ExpProgress`): why EXP needs the level.
- `leafpeek/builtin/status_bar.py` (`LevelAndExp.complete`): when the level can be worked out without being read, and when not
  (no level read yet in the stint, or the EXP below 0.5% of the level).
- `leafpeek/host/diagnostics.py` (`Moments`): how LeafPeek already notices a level that stays unread, to record it.
- docs/design.md sections 7.2 and 8.2: the rules for accepting the level and EXP and for EXP progress.
- The level-digits item (docs/work/2026-12-01-milestone-6-windows/2026-12-14-level-digits-7-and-8-from-windows-recordings-whose-labels-the-owner-checked):
  the fix for the cause seen on 2026-12-14.
- docs/recordings.md, "A new level digit": how a missing digit is learned.
- Asked for more material; the owner is away and none was provided.

## Origin

The owner, 2026-12-14, in play on Windows. The Mac session suggested the wording.
