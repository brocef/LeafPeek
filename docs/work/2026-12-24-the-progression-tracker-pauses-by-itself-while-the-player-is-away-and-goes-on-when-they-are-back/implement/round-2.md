# Implement, round 2

After two reviews of 6985a60a, one on each computer. Each mend has a test that failed before.

**Mended**

1. **A capture that failed for a moment ended the wait while a window of the game was open** (Windows reviewer, with the real engine). For the first 3 seconds the state has no areas and the last picture's time, which looked like a window that closes. A state without any area now says nothing of windows.
2. **The computer's sleep counted** if it began less than two minutes after the last sign (Mac reviewer). No picture for the two minutes or longer is now judged by the first picture after it: with a sign in it the time counts, without one it does not.
   Python's clock on Windows is `QueryPerformanceCounter` from 3.13 on; Microsoft's documentation says that it counts the time of standby and hibernation. Not tried with a real sleep.
3. **The request to show the inventory** ran out during a wait. Its five minutes now begin when the player is back.

**Tests for rules that none held:** the settings reach the tracker through the plugin; LeafPeek stopped, not crashed, during a wait; the line's colour; the order of the card's last line; `Not now` as a sign. The random sessions have sleeps too.

**Left as it is**

- After `failed` and then `minimized`, the engine's `capture_resumed` names the first reason, so the return is no sign, and the wait goes on until the next one. It costs only time.
- The log counts the time of a minimised game as silence, so its line then ends with "the game is back".
- The list of stretches grows with each failed capture: 3 ms a drawing after 8,000 to 10,000 of them.
- Criterion 10's "the same bytes" is tested by the length, the saved seconds and the panel, not by a comparison with the old version's file; the Mac reviewer compared 60 random evenings through both.

An item of its own: a session that is started while the game is minimised counts that time, as before this change.

That item is `leafpeek.work/2026-12-24-progression-tracker-a-session-started-while-the-game-is-minimised-counts-that-time`.

## What the Windows reviewer tried, on 6985a60a

| Tried or found | What became of it |
| --- | --- |
| The real engine with a stored picture and the inventory open: one `timed_out`, or two `failed` in a row, ended the wait with "the inventory". `off_screen` and `stream_lost` did not | Mended, 1 above |
| Rules broken on purpose that no near test caught (the 40 random sessions were left out): the settings not handed on, `close` putting the time back, the line without its colour, the request before the wait on the card | A test for each |
| `Not now` as a sign had no test | A test |
| A session started while the game is minimised counts that time, as before | An item of its own |
| `failed`, then `minimized`: the return is no sign | Left, costs only time |
| The log counts minimised time as silence | Left |
| When somebody buys in the player's own shop, the scroll position could perhaps change by itself. Assumed, not seen | Left. It would be a false sign, so the session would run on, as before this change |
| 400 random sessions of its own, with a closed window, new characters, changed settings, late events and End followed by more events: 394 agreed with its count. The other 6 have a new character in the very second in which the two minutes end | Meant so: a sign in that picture says that the player was there |
| 31 stored recordings: a window came and went within three pictures in 3 of them, in at least two because the player pointed at items | None is a known absence, so flicker during a real one is not excluded. `tasks/win-player-away.yaml` will tell |
| Speed: 0.5 ms a drawing with 1,000 stretches, 3.1 ms with 10,000 | Enough |

**After the mends:** 600 new random sessions, with sleeps among them, agree with the plain count; the near tests pass (1,075).

**Not checked by it:** a running host with the plugin as a program of its own, a plugin restarted after a crash, the card in a browser, and a real absence.
