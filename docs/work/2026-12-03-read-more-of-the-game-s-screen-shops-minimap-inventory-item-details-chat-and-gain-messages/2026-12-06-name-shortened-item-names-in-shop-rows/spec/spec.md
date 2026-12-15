# Spec: Name shortened item names in NPC shop rows

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/reading/shops` | Partial | Partial | a row whose name the game shortened is given its full name, and its ID when only one item has that name, when the tables leave one name it can be; a shortened equipment scroll that could be several tiers is named by its picture's tier |

No taxonomy terms change. No other capability changes: the Market Analyzer reads only player shops; the Debugger draws the
row's `name` as it is given.

## Problem

The NPC-shop reader keeps a row's text as the game shows it (`ShopItem.name`, `leafpeek/builtin/shop.py:49`, "the game
shortens long names") and looks it up with `items.named(name, among)` (`shop.py:166`), which finds only whole names
(`leafpeek/tables/items.py:90-94`). A shortened row ("Return Scroll - Nearest To...") so gets no full name and no ID.
The capability record says so ("The ID is none when the name ... is shortened", `docs/capabilities/reading/shops/description.md`).

The player shop already names such rows: `items.shown_anywhere(shown, icon)` (`items.py:118-139`) gives the one name that
begins with the shown text in any category, and, with the slot's fingerprint, settles a shortened equipment scroll that could
be any of the four tiers by the tier's picture (`_by_tier`, `items.py:147-158`; `tier_icons`, `items.py:199-220`).
`items.identify(shown, category)` (`items.py:108-115`) does the same beginning lookup within one category.

### Measurement (2026-12-14, Mac, the owner's recordings read in place)

A script in the session's scratch folder ran the shop reader (`analyse(frame, [shop.EXTENSION])`) on every frame of all 77
recordings in `~/LeafPeekData/recordings` (6,841 frames; it wrote nothing there). NPC shops are open in 744 frames of three
recordings (auto-session-20261204-105026: 511, sizes-lg-2026-12-03: 125, sweatbottom-shop: 108). `~/LeafPeekData/reports` is
empty. The reader read 7,017 rows (counted once per frame); 645 have no ID:

- 495 are whole names that several items share (Red Potion, Blue Potion, Lemon, Leaf, Pet Food): out of scope.
- **150 are shortened**, three names:

| Shown | Side, tab | Rows | Full name (`shown_anywhere`) | ID after | The slot's picture says |
|---|---|---|---|---|---|
| Return Scroll - Nearest To... | stock (use, etc, equip tabs); own, use | 92 + 18 | Return Scroll - Nearest Town | none: two IDs (2030000, 2030011) share the name | `pictures.json`: Return Scroll - Nearest Town |
| Return Scroll to Forgotten... | own, use | 26 | Return Scroll to Forgotten Hollow | 2030007 | `pictures.json`: Return Scroll to Forgotten Hollow |
| Dagger Attack Scroll: Grea... | own, use | 14 | Dagger Attack Scroll: Greater | 2043302 | the Greater tier's picture (below) |

So today 150 rows have the shortened text and no ID; after this change all 150 have their full name, and 40 of them an ID
(the other 110 share the name with a second ID, as a whole "Return Scroll - Nearest Town" would). For every one, the picture
names the same item or tier, so none would read as another item. `items.identify` with the own tab's category gives the
same three names. In these frames no shortened name could be several items, so the tier rule settles nothing here.

### NPC shops and tiered scrolls

No NPC shop in the recordings sells an equipment scroll: every scroll on a stock side is a Return Scroll. Equipment scrolls
reach the NPC shop on the **own** side, where the player sells from the Use tab: the 14 Dagger rows are the player selling
a Greater scroll (auto-session-20261204-105026, buy-back view). A kind whose shortened text stops before the tier (as the
player shop's "Overall Armor DEX Scroll:...") would be four candidates there too.

**The NPC shop cuts the picture differently from the player shop.** The tier icons (`leafpeek/tables/tier-icons`) were cut
from player-shop slots, where the slot is cut at `player_shop.SLOT`. The NPC shop's own slot picture (`shop.slot`,
`shop.py:146-149`, from the row's corner; its item picture 2 pixels in, as `learning.py:98` cuts it) is cut as the inventory
cuts slots: 382 NPC rows checked against `pictures.json` match only at that cut. The game draws an item's picture at
different places in the two windows, by an amount that depends on the item (Diamond and Dragon Skin: 1 and 2 pixels in the
owner's player-shop captures), so no single shift turns every player-shop fingerprint into an NPC one. For the scroll tiers:

- The Dagger Greater rows' slot, at the NPC cut, has fingerprint `405f01a9636901f0`; the Greater crop
  (`tier-icons/greater.png`) is found in it exactly (0 differing pixels of 18 x 16 x 3) in rows 6-21 and columns 12-29 of
  the 36 x 36 `shop.slot`. "The NPC cut" here is the 32 x 32 picture at `shop.slot` from (2, 2), as `learning.py:98` and
  `tools/learn_pictures.py` cut it; its fingerprint part is rows 4-19, columns 14-31 of `shop.slot`, so the scroll's part is
  2 pixels below and 2 to the left of it (and 4 rows below `shop.slot`'s own rows 2-17, same columns).
- The inventory, cut the same way, shows the same: a scan of every third recorded frame's inventory found Greater scrolls
  (`405f01a9636901f0`, auto-session-20261204-105026, capture-20261208-122122 and -122127) and Intermediate scrolls
  (`bc46436dbbb912d5`, capture-20261208-122122 and -122127) whose picture, cut at that shift, is the tier crop exactly.
- Lesser and Chaos scrolls were not seen at the NPC or inventory cut.

So a picture cut 2 pixels left of and 2 below the NPC cut (rows 4-35, columns 0-31 of `shop.slot`) has the player-shop cut's
fingerprint for Greater and Intermediate, and the tier table applies to it unchanged.

## Goals

1. An NPC-shop row whose shown text ends in "..." is given the full name, and its ID when the full name has one ID in the
   allowed categories, when the tables leave exactly one name it can be:
   - on the own side with a known tab, the one name of the tab's category beginning with the text (`items.identify`);
   - otherwise (the stock side, or no single tab category, or several names in the tab's category), `items.shown_anywhere`
     with the row's picture fingerprint cut as the player shop cuts it, so the tier rule applies; on the own side, the full
     name it gives must be a name of the tab's category, or the row keeps its shown text and no ID.
2. A row the tables do not name keeps its shown text and no ID, as now. A whole name is looked up as now.
3. Nothing in `leafpeek/tables/` changes.

## Non-goals

- Whole names that several items share keep no ID (Red Potion, Return Scroll - Nearest Town).
- Fingerprints at the NPC cut in `tier-icons.json` (a table file; the shifted cut needs none).
- The learning step: it already leaves out names holding "Scroll: " and shortened names (`learning.py:99`); a newly named
  row is learned like any whole-named row.
- Browser pictures: the tier rule's exact fingerprint never matches a browser's near colours, so a tiered row there stays
  unnamed; the beginning lookup works there as on the game's own pictures.
- A `shown` field keeping the shortened text: the player shop does not keep it either.

## Design

`shop.py`:

- `TIER_CUT = (slice(4, 36), slice(0, 32))`: the part of `slot()` cut as the player shop cuts its slots, where the tier
  icons were measured (2 pixels left of and 2 below the inventory's cut, which the NPC shop shares). Comment with the measure.
- `_named(shown, among, picture) -> tuple[str, items.Item | None]`: the row's name and item.
  - not ending in "...": `(shown, items.named(shown, among))`, exactly as now;
  - own side with one category (`among` of size one): `items.identify(shown, category)`; if found, `(item.name, item)`;
  - otherwise `items.shown_anywhere(shown, slots.fingerprint(picture[TIER_CUT]))`; None gives `(shown, None)`; a full name
    gives `(full, items.named(full, among))`, unless `among` is given and the name is in none of its categories
    (`items.known(full, category)` for each), which gives `(shown, None)`.
- `_rows` calls `_named` and builds `ShopItem(full, ...)`. The fingerprint is computed only for a shortened name.
- `ShopItem.name`'s comment: the full name when the tables name a shortened one; otherwise as shown.

`items.py`: unchanged.

## Acceptance criteria

New behaviour:

1. On made pictures (`tests/test_shop.py`): a stock row "Return Scroll - Nearest To..." reads as "Return Scroll - Nearest
   Town" with no ID; an own row "Return Scroll to Forgotten..." on the use tab as "Return Scroll to Forgotten Hollow", 2030007.
2. On made pictures: an own row "Dagger Attack Scroll:..." (the use tab) with each tier's crop pasted at `slot` rows 6-21,
   columns 12-29 reads "Dagger Attack Scroll: <tier>" with that tier's ID, for all four tiers; with no icon there, or with the
   icon moved by one pixel, it reads "Dagger Attack Scroll:..." with no ID.
3. On a committed real crop of an NPC-shop own row ("Dagger Attack Scroll: Grea...", auto-session-20261204-105026 frame 351,
   row 5) and a committed real inventory slot of an Intermediate scroll (capture-20261208-122122): the picture at `TIER_CUT`
   has the table's Greater and Intermediate fingerprints. The crops hold only a row or a slot (no name of any player).
4. `tests/test_shop_recording.py`: the recording's stock row reads "Return Scroll - Nearest Town" (400 mesos) and the read
   count stays 771.
5. An own row whose shortened text names an item of another category only (made picture, tab forced to "etc", text
   "Return Scroll to Forgotten...") keeps its text and no ID.

Must not change:

6. Whole names read as before (`tests/test_shop.py` as it is, `tests/fixtures/windows/npc-row-*.png` tests).
7. A shortened text that could be several names, with no tier icon, keeps its text and no ID (made picture, "Return
   Scroll to ..." on the stock side).
8. The test suite passes, `leafpeek check-rules leafpeek/` exits 0, `tcw validate` reports 0 errors; the measurement
   script, kept in this item's folder (`resources/measure.py`, run with the repository on `PYTHONPATH`; it reads the owner's recordings
   and writes one JSON file where it is told), run before and after the change, gives the 150 rows the full names in the
   table above and changes no other row. Its before and after summaries are kept beside it (`resources/measurement.md`).

## Risks

- **Lesser and Chaos at the shifted cut were not seen.** If the game draws them elsewhere in the NPC shop, their
  fingerprint is unknown and the row keeps its shortened text: never another tier, since the lookup is by exact fingerprint
  and the four tier pictures differ.
- **A misread letter in a shortened text** could make it begin another name. The row is read only when every pixel is ink or
  background (`_line`), the same guard whole names rely on; the measured rows all agree with their pictures.
- **The item table refresh** (another builder, now) may add names: a text that one name fits today may fit two after, and
  then stays unnamed, as the rule wants. The criteria are re-run on the refreshed table when the branches meet.
- **The `name` field's meaning changes** for named shortened rows (full instead of shown). Consumers: the Debugger draws it,
  the description-font sampler takes it as the row's text (`descriptions._row_text`; `candidates` takes a whole name too),
  the learning step records it (a full name, as the player shop already gives), and `tools/learn_pictures.py`, which calls
  `shop._rows` and writes `pictures.json` names, now writes a full name where it could have written a shortened one. No
  consumer needs the shortened text.

## Independent read before implementing (2026-12-14)

The adversarial spec reviewer read the request, spec and plan (verdict: proceed with notes; DONE). It found no way for the
rule to give a wrong name or ID, checked `TIER_CUT` on the real frame (auto-session-20261204-105026 frame 351), and found
that no consumer of `ShopItem.name` breaks. Taken:

- Criterion 8 could not be repeated by anyone else: the measurement script is now kept in this item's `resources` folder, with the
  before and after summaries.
- "The NPC cut" was used without saying from where: defined in the Measurement above in terms of `shop.slot`, and in the
  `TIER_CUT` comment and `docs/items.md` the same way.
- `tools/learn_pictures.py` added to the consumers in Risks.

Left out: `docs/game-data.md:62` is about gain messages, not shops. Re-running the criteria on the refreshed item table
belongs to whichever of this change and the table refresh merges second; noted in the implement round for the orchestrator.
