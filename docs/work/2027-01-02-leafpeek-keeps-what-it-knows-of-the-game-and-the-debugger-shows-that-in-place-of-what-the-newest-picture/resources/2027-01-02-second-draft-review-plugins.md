# Second draft: what the plugins' side found (Windows session, 2 January 2027)

**No place in `game`**
- a. Whether pictures come at all (tracker.ts:293; session.ts `add`): `picture: arriving|paused|lost, at`, and `screen` (login, Cash Shop, in play).
- b. Player's shop type whole (market_analyzer/rows.ts:93-123): own shop's button (open, being stocked, unread, not asked), BUY ITEM, page with certainty.
- c. Which opening of a window: `opening: number`; rows, seller, changes name it.
- d. Hover's outcome: about 20 reasons (hovers.ts:40-43, under-mouse.ts:56-71), rows it could be; stats of a hovered piece with doubts.
- e. `to_sell`, `dragged_item`, `character_info`.
- f. `under_mouse` with item and no `slot` = place not known (party_quester/index.ts:108-113); say so; slots it could be.
- g. EXP as a percentage alone.

**`Change`**
- a. says not where: tab, slot, row, item, opening, play. b. moved: changes of one cause share a number. c. name HP and MP.
- d. before/after need null or the three forms. e. `death_updated` amends an earlier event: number, or wait. f. `stint_started` missing from the list.
- g. after a late start: never changes from before the first `game`.

**Wrong programs that compile**
- a. `latest` without age. b. `| string` swallows the words: `(string & {})`. c. missing taken for empty; `one_of: []` -> null for no idea.
- d. adding overlapping pieces: flat `slots` only if whole, else null. e. comparing across play/opening: helper `same`. f. adding a change to a value from `game` counts twice. g. `at_most: number | null`.

**Step 1:** types whole, unfilled fields missing "not_built_yet"; builder makes sequences with changes; one recorded book per plugin with `game` beside `values`; HP/MP changes in step 1; measure messages with four plugins before step 4, perhaps only what changed on the way.

**Asked:** identity of a shop row over visits: the plugin's (visits stay there). Answer: yes.
