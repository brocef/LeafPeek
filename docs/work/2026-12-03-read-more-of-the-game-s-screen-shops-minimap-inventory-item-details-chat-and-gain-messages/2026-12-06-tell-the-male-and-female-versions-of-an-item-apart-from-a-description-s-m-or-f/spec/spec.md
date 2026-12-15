# Spec: descriptions use a name's (M), (F) and (+N) endings

## Capability changes

- **Changed**: `leafpeek.capabilities/reading/item-descriptions`. A description of equipment that shows (M) or (F) gives
  the game ID of that gender's version when both versions share the name; and a name that reads two ways and ends in
  (M), (F) or (+N) is read on every set of letters. No new capability; no taxonomy change.

## Problem

1. **No ID for the two versions.** `Description.id` comes from `items.named(...)` and `Item.id`
   (`leafpeek/builtin/descriptions.py:325-328`, `leafpeek/tables/items.py:29-32`), which is None when several IDs share a
   name. The tables hold 11 names that a male and a female version of a piece of equipment share (Red, Blue and Black
   Cloth Vest; Green, Blue and Red Bennis Chainmail; Dark Shadow; Red, Blue and Black Cloth Pants; Dark Shadow Pants), so
   their descriptions give `id` None although the description says "(M)" or "(F)" (`_name` parses it, line 138).
2. **Two readings with an ending are both dropped.** `_name` (`descriptions.py:142-155`): when the bold letters give more
   than one reading (a point and a comma look alike), line 148-149 keeps the readings for which `items.known(t)` is true,
   with `t` the whole text, ending included. No item is named "Dr. Lim Hat (+3)", so both "Dr. Lim Hat (+3)" and
   "Dr, Lim Hat (+3)" are dropped and the reading is `unreadable`. Lines 150-151 (the windows set only) parse
   `NAME_FORM` first and check the name alone (there are two font sets, crossover and windows). Reproduced on a made picture of "Dr. Lim Hat (+3)" in orange with the
   crossover set: `unreadable`, with the texts `('Dr, Lim Hat (+3)', 'Dr. Lim Hat (+3)')`. Not seen in a recording (no
   recorded description has a point or comma in its name).

## What the evidence says about which version is which

The game's equipment IDs carry the gender in their thousands digit, `(id // 1000) % 10`: 0 for the male version, 1 for
the female. Checked against everything this project has:
- **The tables** (`leafpeek/tables/items.json`): each of the 11 shared names has one ID with digit 0 and one with digit 1,
  in the same sub-category (1040010 and 1041011 for Red Cloth Vest, 1060059 and 1061068 for Dark Shadow Pants). Of the
  game's own (not Cash Shop) equipment, Tops, Bottoms and Overalls are split between digits 0 and 1 (90/94, 80/89,
  50/45), with 1 top and 6 bottoms at digit 2 (for both); every other kind (hats, shoes, gloves, capes, earrings, shields,
  weapons) has digit 2 or 3. Cash Shop equipment has digits 2, 5, 6 and 7, never 0 or 1.
- **The owner's recordings**: every description that showed (M) or (F) in the Mac recordings with descriptions
  (`auto-session-20261204-105026`, the inventory captures of 2026-12-08, `own-shop-open`, `sweatbottom-shop`, the other
  recordings listed in `tests/test_descriptions.py` `WITH_EQUIPMENT`, and the task pictures `description-moved-up-1..4`)
  matches it: Dark Master Sergeant (M) 1040032, Blue Shark (F) 1041037, Red Sauna Robe (F) 1051004, Dark Avenger (F)
  1051016, Sky Sneak Pants (F) 1061039. None of the ~100 other names read there has an ID with digit 0 or 1. (No Windows
  pictures of descriptions are in the data folder; the windows letters read only white names without endings anyway.)
- **OSMS's data**: the tables keep only IDs, names, categories, sub-categories and whether the Cash Shop sells an item
  (docs/game-data.md); OSMS's files were not looked at for a gender field. *Assumption*: none is needed, since the ID
  says it, and adding a field would change the tables' format and `leafpeek tables update` for no gain.

## Goals

1. A description that shows (M) or (F) gives, as `id`, the one ID among the name's IDs (in the categories the reader
   already allows) whose gender digit matches; None when no ID or more than one matches.
2. `_name` checks every reading against the tables by its name alone, without the (M), (F) and (+N) endings, with every
   set of letters.
3. A white name that is itself a whole equipment name ending in " (M)" or " (F)" is read whole, with no gender. Eight
   Cash Shop items have such names (Dark Force Horns (M) and (F), Dark Force Mail (M) and (F), Maple Doctor's Scrubs (M)
   and (F), Powder Butler's Digs (M), Powder Maid's Getup (F)); before this change "Dark Force Horns (M)" (1007167) was
   read as "Dark Force Horns", another item (1007171), with that item's ID. Found by the spec review; added 2026-12-14.

## Non-goals

- Inferring "unisex" from the absence of (M)/(F): a description without an ending keeps today's rule (`Item.id`, None
  when the name is shared). Blue Moon (an earring 1032011 and a female top 1041078) stays None without "(F)". The
  evidence that the game always writes the ending on gendered items is 5 items; using its absence would turn that
  into a guess (design 6.4).
- Other readers (inventory, shops, gain messages): lists show no gender.
- Cash Shop equipment: its IDs' thousands digit follows other rules (digit 5, 6, 7 seen); it is only included when its digit
  is 0 or 1, through the same rule, and no recording shows a gendered cash item.
- `leafpeek description-font`'s learning of name letters, which compares a line with the shop row's text: a gendered
  line does not fit the row's name and is skipped (`leafpeek/tools/description_font.py:149-164`), not misread. Left as it is.
- The windows letters' gaps (orange names, endings) recorded on the capability.

## Design

- `leafpeek/tables/items.py` gains `gender(item_id) -> str | None`: "M" for an equipment ID (first digit 1, seven digits)
  whose thousands digit is 0, "F" for 1, otherwise None; and `Item.of_gender(gender) -> int | None`: the one ID of
  `ids` with that gender, or None. The rule's source and evidence go in docs/game-data.md.
- `DescriptionReader.read` (`descriptions.py:319-328`): `id = item.of_gender(gender) if gender else item.id`. A shown
  gender that no ID of the name has (a misread, or a rule the game breaks) gives None, never an ID of the other gender.
  This applies to a name with one ID too: today it gets that ID whatever gender shows; after the change, a gender that
  contradicts its one ID gives None (design 6.4). No recorded case does.
- `_name`: one filter, `items.known(parsed[1])` on `NAME_FORM`'s name, applied when there is more than one reading or the
  set is windows (as today for windows). The comment keeps both reasons.
- Docs: docs/game-data.md "Names that several items share", design section 11 (the line on shared names) and the
  section 6.4 item-descriptions bullet if it needs it, the capability's description, and `Description.id`'s comment.

## Acceptance criteria

1. `items.gender(1040010) == "M"`, `items.gender(1041011) == "F"`, `items.gender(1002003) is None` (a hat, digit 2),
   `items.gender(2000000) is None` (not equipment).
2. For each of the 11 shared names, `Item.of_gender("M")` is its digit-0 ID and `of_gender("F")` its digit-1 ID
   (`tests/test_game_tables.py`), and every Equip item's IDs have at most one per gender.
3. Made pictures (crossover set, `tests/test_descriptions.py`): "Red Cloth Vest (F)" white gives `id` 1041011 and
   gender "F"; "Red Cloth Vest (M)" gives 1040010; "Dark Shadow Pants (M) (+3)" orange gives 1060059, improved 3;
   "Blue Moon (F)" gives 1041078; "Blue Moon (M)" gives None; "Blue Moon" with no ending gives None (unchanged).
4. A made picture of "Dr. Lim Hat (+3)" in orange (two readings) reads as name "Dr. Lim Hat", improved 3, id 1002996,
   with the crossover set (it is `unreadable` before the change); "Dr. Lim Hat" white still reads as before.
4b. Made pictures of "Dark Force Horns (M)" and "Dark Force Mail (F)" in white read with that whole name, gender None,
   and IDs 1007167 and 1057237.
5. Recorded (owner data, skipped without it): the five gendered descriptions above, at the frames the scan found them
   in `auto-session-20261204-105026`, read with the same name, gender and ID as before the change. The existing
   recorded description tests pass unchanged.
6. The windows set's behaviour changes only where a name read several ways ends in an ending, which is the fix (and
   `engine/samples.py` then keeps no sample of it, since it is no longer unreadable): the existing windows description
   tests pass.
7. Full test suite, `leafpeek check-rules leafpeek/` exit 0, and `tcw validate` with 0 errors.

## Risks

- **The digit rule is wrong for some item.** Bounded: it only adds an ID where the name's IDs differ by digit and the
  shown gender picks exactly one; a wrong pick needs two same-named IDs whose digits lie about their gender, and all 11
  agree with their sub-category split and the 5 recorded cases.
- **A misread gender** (an F read as an M) would give the other version's ID. The bold letters F and M are far apart in
  shape, and the ending is read as part of one whole-name reading; no misread ending was seen in the recordings.
- **A Cash Shop item that only men or only women can wear** (added after review round 1). The eight Cash Shop names that
  end in "(M)" or "(F)" are read whole on the assumption that the game adds no ending of its own to Cash Shop items, whose
  IDs carry no gender digit. No recording shows such an item, so this is not seen, only assumed. If the game adds the
  ending from a gender requirement instead, the picture "Dark Force Horns (M)" would be 1007171, not 1007167, and a Cash
  Shop item with one ID and an added ending would lose its ID (a safe failure). Filed as a low-priority follow-up.
- **The merged filter changes the crossover set**: a reading with an ending that was dropped before is now kept.
  That is the fix; a reading without an ending is checked as before.
