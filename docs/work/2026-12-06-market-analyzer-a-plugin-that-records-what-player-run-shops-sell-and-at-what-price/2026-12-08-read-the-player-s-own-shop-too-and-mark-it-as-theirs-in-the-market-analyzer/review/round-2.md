---
verdict: accepted
judges: 2
---

# Review, round 2

Separate read-only reviewer (tcw:reviewer). Market Analyzer, player-shop, Debugger and status-bar tests 247 passed;
check-rules and tcw validate clean; criteria 1 to 8 and 10 met, 9 partly (full suite by the implementer: 1,157 passed).

Round 1's findings are fixed: `character_name_folded` equals `character_name` on all 1,205 frames where the latter is
read (every 5th frame of the 76 recordings) and is never read where it is not; `character_name` itself is unchanged; the
duplicate-column error is treated as done; overlay and Debugger both use the last name read. The new reader costs about
0.7 ms a frame. The own-shop recording is marked as the player's own on 40 of 40 frames; two other players' captures are
not.

Belongs to this change, minor (left as notes): the comment above `SAME_PLACE` in the Debugger says the name's label
shows the folded name, which is not so for a name with I or l; while an identity check runs, the previous character's
name is still used (no wrong mark in practice, since a shop closes when its owner leaves).

Needs a separate change: the player-shop reader does not check its seller and title for covers; a covered end gives a
shortened or different name (69 and 9 of 237 covers tried), which can wrongly mark a shop as the player's own and splits
Market Analyzer visits (new item). Names with I or l are tested only on drawn pictures.
