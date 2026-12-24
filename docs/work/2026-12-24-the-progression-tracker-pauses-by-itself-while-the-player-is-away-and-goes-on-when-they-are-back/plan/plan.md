# Plan

Building begins when the Overview's cards are in main, since both change `leafpeek/plugins/progression_tracker/main.py`.

1. **The dot** (`leafpeek/builtin/minimap.py`): the value `minimap_dot`, not announced. First cropped minimaps as test pictures: standing, walking, a dot beside and under a red one, a yellow thing in the map's picture, the small minimap, a browser's. No player's name is in them. Measure its time.
2. **`leafpeek/helpers/presence.py`**, with tests of every sign, of what is no sign, and of each case of doubt (criteria 4 and 5). It holds times and the last values only, and asks nothing of the system.
3. **The rates** (`leafpeek/helpers/rates.py`): the window spans time that counts, in `add` and in `per_hour`. A test with today's minimised game first, which fails. The design's sentence on `RateTracker` says it. It can go in before all else, since it mends a fault that is there now.
4. **The tracker:** `Session` gets one more reason to be away beside the game's. Today `_away_since` has one reason only, and `game_window_found` clears it: two reasons need two times, and the time left out begins with the earlier one. Tests first: criteria 2, 3 and 6 to 9.
5. **What the player sees:** the status, the line, the two settings; the Overview's card. Criterion 12.
6. **A check over recordings:** `tools/measure_silences.py` is there already and prints the longest time without each sign, in codes and seconds. It is changed to use `Presence` itself, and run on both computers (criterion 1). The Mac's longer recordings, up to 6 minutes, are looked at before the building.
7. **Documents:** design (the helper, the value, section 2: from pictures only), docs/plugins.md (the helper), the tracker's capability, docs/compatibility.md (small minimap, browser at normal size: fewer signs), a release note.
8. A task for the owner is not needed: criterion 15 is met by playing as usual, and the log's lines on silences say afterwards whether two minutes are right.

**Risks**
- A character that stands in one place, uses no MP, is never hit and needs more than two minutes for one monster: taken for away until the next gain. Nothing but time is lost.
- A real absence was seen in single pictures only, so finding one is first tried in real play.
- The length steps back by two minutes when an absence is found. It is right, and it is said in the line.
- Two yellow colours are measured from one computer and one browser; the Mac's pictures are to be looked at in step 1.
