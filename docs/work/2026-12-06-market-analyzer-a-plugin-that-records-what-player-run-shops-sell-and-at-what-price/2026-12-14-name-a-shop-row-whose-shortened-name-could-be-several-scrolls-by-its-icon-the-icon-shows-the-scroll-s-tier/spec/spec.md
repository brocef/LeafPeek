# Spec: Name a shop row whose shortened name could be several scrolls by its icon

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/reading/player-shops` | Partial | Partial | a row whose shortened name could be several items is read when the candidates differ only in their ending (the tier of an equipment scroll) and the row's icon is a learned icon of exactly one candidate's ending; otherwise it stays unread, as now |
| `leafpeek.capabilities/tools/tier-icons` (new) | - | Partial | `leafpeek tier-icons` learns which icon shows which ending from player-shop rows whose own text names one item, with no labelling by hand |

The Market Analyzer takes the player-shop value as it is (`leafpeek/plugins/market_analyzer`), so it records these rows with
no change of its own; its capability record does not change. No taxonomy terms change.

## Problem

A player-shop row's name is looked up by `items.shown_anywhere` (`leafpeek/builtin/player_shop.py:279`). For a name shortened
with "..." it takes every name of every category beginning with the shown text, at most two per category
(`leafpeek/tables/items.py:104-116`, `_beginning` at `:83-91`), and returns None unless exactly one name is found. `_row` then
returns None (`player_shop.py:280-281`): the row is dropped and the Market Analyzer never records it.

The item table has 208 equipment scrolls, 52 kinds in four tiers each ("Overall Armor DEX Scroll: Lesser", "...: Intermediate",
"...: Greater", "...: Chaos"; all in Use). A shop row 161 columns wide (`TEXT_WIDTH`, `player_shop.py:62`) shortens many of
them before the tier, or inside the tier's first letters, so the four are left.

### Measurement (2026-12-14, Windows)

A script in the session's scratch folder read every frame of `~/LeafPeekData/recordings` and `~/LeafPeekData/reports` in place
(842 frames, 22 recordings and 3 reports, 2560 x 1440, 1366 x 768 and 1280 x 720; it wrote nothing there and printed no
seller's name or title), with `analyse(frame, [descriptions, player_shop, shop, inventory], font_set="windows")`. 269 frames
show a player shop; none shows an NPC shop. For each row it took the row's own name text (`_row_line`) and the slot's
fingerprint (`slots.fingerprint`, `leafpeek/builtin/slots.py:132-134`: a hash of rows 2-17, columns 12-29 of the 32 x 32
slot, which leaves out the count).

**Every scroll of one tier has one icon, and the tiers' icons differ.** 102 rows (counted once per frame) were read by the
reader with a full name ending in a tier, whole or shortened so that only one name fits ("Gloves Accuracy Scroll: G..."):

| Icon (fingerprint) | Looks | Rows | Different scrolls | Tier |
|---|---|---|---|---|
| `300c00f90de4636f` | gold | 17 | 6 (Bow Attack, Claw Attack, Earring Evasion, Gloves Accuracy, Shoes Evasion, Shoes Speed) | Greater |
| `3cb8aa807af1b781` | copper red | 17 | 6 (Bottomwear MP, Claw Attack, Gloves Crit. Rate, Hat Accuracy, Shoes Speed, Topwear HP) | Intermediate |
| `89475af393cad2ab` | dark grey | 3 | 3 (Cape Accuracy, Dagger Attack, Gloves Crit. Rate) | Chaos |
| `0255e2739811e37c` | blue grey | 2 | 2 (Gloves Attack, Shoes Speed) | Lesser |
| `de6374fdd91c0a77` | pale gold (sold row) | 36 | 3 (Bottomwear MP, Earring LUK, Hat Accuracy) | Greater |
| `810d59d04c8da053` | pale red (sold row) | 27 | 3 (Bottomwear DEF, Cape LUK, Gloves Attack) | Intermediate |

No icon was seen with two tiers, and no tier with two icons except that a sold row's icon is greyed, a fingerprint of its
own (`player_shop.py:273`, a sold row's other colours). Only 3 of the 23 scrolls read whole (Bow Attack and Claw Attack
Greater, Earring LUK Greater); the rest are shortened inside the tier so that only one tier fits. The sold Lesser icon
(`1bf48ef904801fbc`, pale blue grey) was seen once, on a dropped row, and a sold Chaos icon never. Each icon is the same
scroll picture in another colour, so "Lesser is light grey" in the request is the sold rows' paleness; Lesser for sale is
blue grey.

**Dropped rows.** 45 rows (once per frame), in 9 recordings, were dropped because `items.known` accepts their "..." text and
`shown_anywhere` returns None. All are equipment scrolls, 8 names: Staff Magic Attack Scroll:... (11), Gloves Magic Attack
Scrol... (12), One-Handed Axe Attack S... (11), Wand Magic Attack Scroll:... (3), Earring Crit. Damage Scr... (3), Overall
Armor LUK Scroll:... (3), Overall Armor DEX Scroll:... (1), Overall Armor INT Scroll:... (1). In every one the price and the
count read, so the name alone dropped it. With the six icons above learned, 44 of the 45 have one tier: the one left is the
sold Overall Armor INT row, whose icon is the unlearned sold Lesser. One of them, an Earring Crit. Damage Scr... row with the
gold icon, was under the pointer, and its description's name, read by eye in the same frame, is "Earring Crit. Damage Scroll:
Greater", as the icon says. Two different Overall Armor DEX listings agree too: the 450,000 row in report-item-20261214-081847
has the copper red icon (Intermediate, near the ~420,000 the Mac session found for that tier), and the 29,888 row the Windows
session captured later the same morning (a single picture, not kept) had the gold icon and a description reading
"Overall Armor DEX Scroll: Greater". The request's Greater row is that second listing.

**Names that do not end in a tier.** 27 of the table's 235 names holding "Scroll" have no tier: AP Reset Scroll, SP Reset
Scroll, Return Scroll - Nearest Town and the eleven Return Scroll to ..., Life Scroll, Ancient Scroll and its three pieces,
Eos Rock Scroll, Orbis Rock Scroll, Pet Ability Transfer Scroll, Myen's Ward Scrolls, Scorched Arcon Scroll, Scroll Crafting
Catalyst, Scroll of Secrets, Tongue Twister Scroll, Treasure Scroll. Their pictures are their own, and none begins like a
tiered scroll. 17 other names hold ": " (Black Sack: Mano, GM Black Sack: Mano Level 20, Omok Piece: Slime, Cashier: Teddy
Bear Clerk ...); each family's endings are different items with their own pictures.

### Other places that shorten names

- **NPC shop** (`leafpeek/builtin/shop.py`): the game shortens its names too (`ShopItem.name`, `shop.py:49`); the reader keeps
  the shortened text and looks it up with `items.named` (`:165`), which takes only whole names, so a shortened row has no ID
  (`docs/capabilities/reading/shops`). No Windows picture shows an NPC shop, so how wide its rows are before "..." on Windows
  is not measured. Its rows show the same slot (`slot`, `:146-149`, the picture 2 pixels inside).
- **Inventory** (`leafpeek/builtin/inventory.py`): shows no names, only pictures, named through `pictures.json`
  (`:65-83`). A tier icon gives only the tier, never which scroll, so it names nothing there.
- **Gain messages** (`items.identify`, `items.py:94-101`): a shortened name there has no icon beside it.
- **Descriptions**: the name line is never shortened; it is read whole or not at all.

So the player shop is the only place where an icon can settle a shortened name and pictures show it happening.

## Goals

1. A player-shop row whose shortened name could be several items is read, with its full name and ID, when all its candidates
   are one name family differing only in the text after their last ": " (their ending), and the row's icon is a learned icon of
   an ending that exactly one candidate has.
2. The icons are learned, with no labelling by hand, by a tool `leafpeek tier-icons` from player-shop rows whose own text names
   one such item (whole, or shortened so that only one name fits), as `leafpeek description-font` learns the bold letters.
3. What it learns is committed as small crops of the icon only (the fingerprint's 18 x 16 part of the slot, no count, no text,
   no player), with a table of each icon's ending and the names that taught it.
4. From the owner's Windows recordings it learns the six icons measured above, and with them the reader reads 44 of the 45
   dropped rows.

## Non-goals

- The NPC shop: no Windows picture shows one, and its rows keep their text without an ID already. A later item can use the same
  icons there once a picture shows a shortened scroll row in one.
- The inventory and descriptions: the inventory shows no names; a tier names no scroll alone.
- Naming any other shortened row by its icon, such as through `pictures.json` (an item whose own picture is known): no dropped
  row of that kind was seen.
- Keeping icon samples while playing, as the host keeps name lines for the bold letters (design section 12.5): the tool reads
  recordings, captures and reports; samples are a later item if recordings prove too few.
- Changing `items.shown_anywhere` for callers that pass no icon, `items.known`, `identify`, or how covered rows are refused.
- A browser's pictures: the player-shop window is not found in them (`player_shop.py:196-197`).

## Design

### The icon table

`leafpeek/tables/tier-icons/` holds one PNG per learned icon, named by its fingerprint (`300c00f90de4636f.png`): the slot's
rows 2-17 and columns 12-29 (`items.FINGERPRINT`, `items.py:164`), 18 x 16 pixels, exactly the part `slots.fingerprint` hashes.
`leafpeek/tables/tier-icons.json` gives each icon its ending and the names that taught it:

```json
{"icons": {"300c00f90de4636f": {"ending": "Greater", "names": ["Bow Attack Scroll: Greater", "Claw Attack Scroll: Greater"]}}}
```

The table is the game's art, not text the system draws, so it holds no font set: one table for every set. An icon whose
pixels differ on another machine has another fingerprint and is simply not in the table until learned there.

The ending is the text after a name's last ": ". It is not tied to the four tiers or to scrolls: any family of names that
differ only there and whose icon shows the ending is learned the same way, and only families seen in pictures are.

### Reading a row by its icon

`items.shown_anywhere(shown, icon=None)` gains an optional fingerprint. With it, when the shortened text could be several
names, the row is named when all of the following hold:

1. every name beginning with the shown text (all of them, not two per category) has the form "base: ending" with one and the
   same base;
2. the icon is in the table;
3. exactly one of those names has the icon's ending.

Otherwise it returns None, as now. A whole name, or a shortened one that only one name fits, is found as now, whatever the
icon. `_row` passes the fingerprint of its slot (the same slot it counts, `player_shop.py:283-285`), for sold rows too.

### Learning: `leafpeek tier-icons`

`leafpeek tier-icons SOURCE... [--font-set SET] [--dry-run]` takes recordings (whole or `NAME:FIRST-LAST`), captures and report
recordings, as `leafpeek description-font` does (`leafpeek/tools/minimap_font.py:53`, `frames`). It reads each frame with the
player-shop reader as it is (the font set given, required on Windows as for the bold letters, `glyphs.tool_font_set`), and
takes every row that reads with a full name of the form "base: ending" whose family (the names with that base) has two or more
endings. From such a row it keeps the slot's fingerprint part, its ending and its name.

An icon is learned when rows of two or more different names agree on its ending and no row shows it with another ending; a
covered icon has another fingerprint and is rarely repeated with a second name, as with the bold letters (design section 9).
Each run starts from the committed table and adds to it: an icon the table has keeps its ending and gains names. Nothing is
written when any icon would get two endings (it names the frames and the names); an icon seen with one name only is reported,
not written. It prints each icon learned or waiting, its ending and its names, and writes the crops and the table unless
`--dry-run` is given. It writes only inside the repository's `leafpeek/tables/`, never in the data folder.

The first run, on the owner's Windows recordings, writes the six icons of the measurement.

### Records

`docs/items.md` says that equipment scrolls' pictures are left out of `pictures.json` because each tier shares one, and that
`tier-icons` names a shortened scroll row in a player shop by its tier's icon; design section 6.5 (player shop) and section 9
(after the bold letters, as another table learned from pictures that name themselves) say the same in short.

## Acceptance criteria

Every criterion is checked by a test on committed crops or on pictures the test draws; none needs a recording.

1. `leafpeek/tables/tier-icons/` holds exactly the six icons of the measurement, each 18 x 16, and `tier-icons.json` gives
   `300c00f90de4636f` and `de6374fdd91c0a77` Greater, `3cb8aa807af1b781` and `810d59d04c8da053` Intermediate,
   `89475af393cad2ab` Chaos and `0255e2739811e37c` Lesser, each with two or more names, every name ending in ": " and its
   icon's ending. A test checks that each crop, placed into an empty slot's fingerprint part, gives its file's fingerprint.
2. A player-shop window the test draws, with a row "Overall Armor DEX Scroll:..." and a price, and the Intermediate crop in its
   slot (for sale, with a count), reads as "Overall Armor DEX Scroll: Intermediate" with that item's ID. With the Greater crop
   it reads "...: Greater"; with the sold Greater crop on a sold row, "...: Greater", sold.
3. The same row with a slot whose fingerprint is not in the table (an empty slot, or a crop with one pixel changed) reads as
   None, as now.
4. `items.shown_anywhere("Overall Armor DEX Scroll:...", icon)` gives the Intermediate name for the Intermediate icon, None
   without an icon, and None for an unknown icon. `items.shown_anywhere("Return Scroll to...", greater)`, whose candidates
   have no ": ", gives None. A test table where an icon's ending is shared by two candidates, or a candidate of another base
   begins with the shown text, gives None.
5. A whole name, and a shortened one only one name fits ("Gloves Accuracy Scroll: G..."), read as before whatever icon is in
   the slot, including another tier's.
6. `tier-icons` run on test frames it draws (rows of two different scrolls of one tier with the same icon) learns that icon;
   with one name only it reports it as waiting and writes nothing for it; with the icon drawn beside two different endings it
   writes nothing, exits non-zero and names both endings. With `--dry-run` it writes nothing. With a committed table it keeps
   every icon the table has.
7. On Windows, `tier-icons` without `--font-set` refuses, as `description-font` does.
8. `.venv\Scripts\pytest` passes, `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` reports 0 errors.

## Risks

- **An icon not learned yet** (the sold Lesser and Chaos icons today, or any icon whose pixels differ on another machine):
  the row stays dropped, as now. It is never given another name: an unknown fingerprint names nothing, and a known one names a
  row only when exactly one candidate has its ending.
- **A wrong label.** A row whose text the reader misreads into another tier's name could teach an icon the wrong ending; the
  two-names rule and the two-endings refusal guard it, as for the bold letters. The measurement had no disagreement in 102 rows.
- **A cover over the icon only.** The pointer over the icon changes its fingerprint, so the row stays dropped (or, in
  learning, adds an icon seen with one name, never written).
- **The request's memory of the DEX scroll.** The request says the Overall Armor DEX row was Greater; its icon is the one six
  Intermediate scrolls share, so it will read Intermediate. If the owner saw it as Greater in the description, the assumption
  that one icon is one tier fails and qa will show it; the Earring Crit. Damage row's description agrees with its icon.
- **Selected or lit rows.** No picture shows a player-shop row lit or chosen; if the game tints the slot then, its fingerprint
  differs and the row stays dropped.
- **The Mac.** The icons were measured on Windows only. If the Mac's capture gives the same pixels (as `pictures.json`
  assumes for items), the table works there too; if not, the Mac learns its own fingerprints with the same tool, and until then
  its rows stay dropped.
