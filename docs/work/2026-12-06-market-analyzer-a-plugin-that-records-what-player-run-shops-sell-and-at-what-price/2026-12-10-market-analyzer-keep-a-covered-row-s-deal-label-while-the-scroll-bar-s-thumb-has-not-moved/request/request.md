From step 5 of the item "Player-shop reader: give the scroll bar's position" (2026-12-10). That item passes on the scroll
bar thumb's position (`scroll_position`, pixels down the track, 0 to 186) and makes the Market Analyzer's rule for a row
under the mouse stricter: a change of position counts as a move of the list. It keeps the shift test in `_unmoved`
(leafpeek/plugins/market_analyzer/main.py), so in runs of identical rows the covered row's label is still withheld.

Asked for: when `scroll_position` is known and the same in the memory and now, skip the shift test, so runs of identical
rows keep the covered row's label.

This is safe only if every scroll moves the thumb by at least a pixel. That has been seen only for clicks on the track
(a 14-row list moved by pages of six, thumb at 0, 93 and 186, m0-p2-dell-2-2026-12-03 frames 300-305). It needs a
recording from the owner of a long list moved one wheel step at a time and one arrow click at a time (QA scenario 3 of
the blocking item), with the positions and rows read at each step, to show whether a wheel step or an arrow click can
move the list without moving the thumb (for example in a list of more than 192 rows).
