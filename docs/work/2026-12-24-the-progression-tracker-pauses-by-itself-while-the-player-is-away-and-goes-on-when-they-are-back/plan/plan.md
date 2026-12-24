# Plan

Building begins when the Overview's cards are in main, since both change `leafpeek/plugins/progression_tracker/main.py`.

1. **The dot** (`leafpeek/builtin/minimap.py`): the value `minimap_dot`, not announced. First cropped minimaps as test pictures: standing, walking, a dot beside and under a red one, a yellow thing in the map's picture, the small minimap, a browser's. No player's name is in them. Measure its time.
2. **`leafpeek/helpers/presence.py`**, with tests of every sign, of what is no sign, and of each case of doubt (criteria 4 and 5). It holds times and the last values only, and asks nothing of the system.
3. **The tracker:** `Session` gets one more reason to be away beside the game's. Today `_away_since` has one reason only, and `game_window_found` clears it: two reasons need two times, and the time left out begins with the earlier one. Tests first: criteria 2, 3 and 6 to 9.
4. **What the player sees:** the status, the line, the two settings; the Overview's card. Criterion 12.
5. **A check over recordings:** a script in `tools/` that runs the finding over stored sets and prints the longest time without a sign, in codes and seconds. Run on both computers (criterion 1). The Mac's longer recordings are looked at here, before the two minutes are final.
6. **Documents:** design (the helper, the value, section 2: from pictures only), docs/plugins.md (the helper), the tracker's capability, docs/compatibility.md (small minimap, browser at normal size: fewer signs), a release note.
7. A task for the owner is not needed: criterion 13 is met by playing as usual with development mode's recording of the finding's times.

**Risks**
- A character that stands in one place, uses no MP, with the small minimap, and needs more than two minutes for one monster: taken for away until the next gain or hit. Told in the documents; the open minimap helps.
- The length steps back by two minutes when an absence is found. It is right, and it is said in the line.
- Two yellow colours are measured from one computer and one browser; the Mac's pictures are to be looked at in step 1.
