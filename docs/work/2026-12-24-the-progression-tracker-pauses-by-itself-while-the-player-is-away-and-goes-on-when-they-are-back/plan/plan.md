# Plan

Building begins when the Overview's cards and `rates-count-time` are in main. The cards change `leafpeek/plugins/progression_tracker/main.py` too.

1. **`leafpeek/helpers/presence.py`**, with tests of every sign, of what is no sign, and of each case of doubt (criteria 4 to 6). It holds times and the last values only, and asks nothing of the system.
2. **One list of stretches left out,** which `RateTracker` holds inside already: made a small class of its own in `leafpeek/helpers/`, used by the length and by both rates. The rates may forget what is older than two windows, the length may not (decision 6). The random comparison first (criterion 7).
3. **The tracker:** `_away_since` has one reason today, and `game_window_found` clears it. Two reasons need two times, and the time left out begins with the earlier one. `seconds` is no longer corrected at the end of each stretch. Tests first: criteria 2, 3 and 7 to 10.
4. **What the player sees:** the status, the line, the two settings; the Overview's card. Criterion 12.
5. **A check over recordings:** `tools/measure_silences.py` is there already. It is changed to use `Presence` itself, and run on both computers (criterion 1).
6. **Documents:** design (the helper; section 2: from pictures only), docs/plugins.md (the helpers), the tracker's capability, docs/compatibility.md (a browser: a window that stands still), a release note.
7. **The task `tasks/win-player-away.yaml`** asks the owner for three minutes of a real absence. The building does not wait for it. When it comes, the script runs over it, and the recording is deleted.

**Risks**
- A character that stands in one place, uses no MP, is never hit and needs more than two minutes for one monster, or one that only walks: taken for away until the next sign. Nothing but time is lost.
- A real absence was seen in single pictures only, so finding one is first tried in real play or with the task.
- The length steps back by two minutes when an absence is found. It is right, and the line says it.
