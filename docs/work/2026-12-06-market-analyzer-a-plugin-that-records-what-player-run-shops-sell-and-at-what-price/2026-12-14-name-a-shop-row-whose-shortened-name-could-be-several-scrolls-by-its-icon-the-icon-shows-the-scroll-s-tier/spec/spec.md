# Spec: Name a shop row whose shortened name could be several scrolls by its icon

Revised after review round 1 (the Mac session's reviewer and Codex, 2026-12-14): the learning tool is dropped; four for-sale
tier icons are committed, the sold ones are computed by an exact rule, and the rule is limited to the four scroll tiers. The
changes are listed at the end. Revised again on the Mac before implementing (2026-12-14): the icons and the committed rows come
from pictures already on the Mac or in the repository, and the Windows-only checks are a separate item ("Changes on the Mac
before implementing", at the end).

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/reading/player-shops` | Partial | Partial | a row whose shortened name could be several equipment scrolls of one kind is read when its icon is one of the four tiers' icons (for sale or sold) and exactly one candidate has that tier; otherwise it stays unread, as now |

The Market Analyzer takes the player-shop value as it is (`leafpeek/plugins/market_analyzer/visits.py:69-71`, `rows_of`), so it
records these rows with no change of its own; its capability record does not change. No taxonomy terms change.

## Problem

A player-shop row's name is looked up by `items.shown_anywhere` (`leafpeek/builtin/player_shop.py:288`). For a name shortened
with "..." it takes every name of every category beginning with the shown text, at most two per category
(`leafpeek/tables/items.py:104-116`, `_beginning` at `:83-91`), and returns None unless exactly one name is found. `_row` then
returns None (`player_shop.py:289-290`): the row is dropped and the Market Analyzer never records it.

The item table has 208 equipment scrolls, 52 kinds in four tiers each ("Overall Armor DEX Scroll: Lesser", "...: Intermediate",
"...: Greater", "...: Chaos"; all in Use). A shop row 161 columns wide (`TEXT_WIDTH`, `player_shop.py:71`) shortens many of
them before the tier, or inside the tier's first letters, so the four are left.

### Measurement (2026-12-14, Windows)

A script in the session's scratch folder read every frame of `~/LeafPeekData/recordings` and `~/LeafPeekData/reports` in place
(842 frames, 22 recordings and 3 reports, 2560 x 1440, 1366 x 768 and 1280 x 720; it wrote nothing there and printed no
seller's name or title), with `analyse(frame, [descriptions, player_shop, shop, inventory], font_set="windows")`. 269 frames
show a player shop; none of these frames shows an NPC shop (the committed Windows NPC-shop crops, `tests/fixtures/windows/npc-row-*.png`,
came from other pictures). For each row it took the row's own name text (`_row_line`) and the slot's fingerprint
(`slots.fingerprint`, `leafpeek/builtin/slots.py:137-139`: a hash of rows 2-17, columns 12-29 of the 32 x 32 slot, which leaves
out the count).

**Every scroll of one tier has one icon, and the tiers' icons differ.** 102 rows (counted once per frame) were read by the
reader with a full name ending in a tier, whole or shortened so that only one name fits ("Gloves Accuracy Scroll: G..."):

| Icon (fingerprint) | Looks | Rows | Different kinds | Tier |
|---|---|---|---|---|
| `300c00f90de4636f` | gold | 17 | 6 (Bow Attack, Claw Attack, Earring Evasion, Gloves Accuracy, Shoes Evasion, Shoes Speed) | Greater |
| `3cb8aa807af1b781` | copper red | 17 | 6 (Bottomwear MP, Claw Attack, Gloves Crit. Rate, Hat Accuracy, Shoes Speed, Topwear HP) | Intermediate |
| `89475af393cad2ab` | dark grey | 3 | 3 (Cape Accuracy, Dagger Attack, Gloves Crit. Rate) | Chaos |
| `0255e2739811e37c` | blue grey | 2 | 2 (Gloves Attack, Shoes Speed) | Lesser |
| `de6374fdd91c0a77` | pale gold (sold row) | 36 | 3 (Bottomwear MP, Earring LUK, Hat Accuracy) | Greater |
| `810d59d04c8da053` | pale red (sold row) | 27 | 3 (Bottomwear DEF, Cape LUK, Gloves Attack) | Intermediate |

No icon was seen with two tiers. 16 of the 52 kinds were seen with a known tier on Windows: Bottomwear DEF, Bottomwear MP,
Bow Attack, Cape Accuracy, Cape LUK, Claw Attack, Dagger Attack, Earring Evasion, Earring LUK, Gloves Accuracy, Gloves Attack,
Gloves Crit. Rate, Hat Accuracy, Shoes Evasion, Shoes Speed, Topwear HP. The Mac session reports that the owner's Mac captures
(capture-20261208-123008 to -123018) give the same fingerprints for Chaos, Intermediate, sold Intermediate and Greater; their
rows (`tests/test_player_shop.py` `ROWS`) add 5 kinds whose tier the row's text shows (Shield Accuracy, Topwear DEF, Spear
Attack, Polearm Attack, Pet Equip Jump); the three dropped rows' tiers (One-Handed Blunt Weapon Attack, Overall Armor DEF,
Overall Armor STR) are known only from their pictures, so they are expectations of the rule, not evidence for it. (The Mac
session later cut the Chaos icon and these rows itself.) The Overall Armor DEX listings agree too: the 450,000
row in report-item-20261214-081847 has the copper red icon (Intermediate), and the 29,888 row the Windows session captured later
the same morning (a single picture, not kept) had the gold icon and a description reading "Overall Armor DEX Scroll: Greater".

**A sold row's icon is its for-sale icon blended over white.** The game greys a sold row (`player_shop.py:279`), and its icon
with it. Every channel of every pixel of the fingerprint part follows

    sold = (68 * c + 187 * 255 + 127) // 255        (that is, round(c * 68/255 + 187): 68/255 of the colour over white)

exactly: checked on every pixel (18 x 16 x 3) of the three pairs seen (Greater `300c...` to `de63...`, Intermediate `3cb8...` to
`810d...`, Lesser `0255...` to `1bf48ef904801fbc`; the for-sale Lesser is the committed crop
`tests/fixtures/windows/shop-covers/row-0-lesser-scroll-count-1-icon-in-hand-colours.png`, the sold one a recorded Windows row,
not committed). The
pixels take 19 values (0, 17, ..., 255 and the slot's 213, 221, 223, 225, 238), each mapping to one value with no conflict; among
integer rules `(A * c + B) >> 8` only A = 68 fits. The Chaos icon has no value outside those 19, and its computed sold icon,
`19c229d4f69c9e11`, is the one a sold row shows: capture-20261208-123018 (Mac) row 3, "Shoes Speed Scroll: Chaos", sold. So
all four sold icons are seen. The same rule gives the sold row's ink and background from the row's for sale ((0, 0, 0) to
(187, 187, 187), (227, 217, 205) to (248, 245, 242)): a sold row is the whole row blended over white. The reviewer's
`round(0.2653 * c + 187.15)` gives the same values on all 19.

**Dropped rows.** 45 rows (once per frame), in 9 recordings, were dropped because `items.known` accepts their "..." text and
`shown_anywhere` returns None. All are equipment scrolls, 8 names: Staff Magic Attack Scroll:... (11), Gloves Magic Attack
Scrol... (12), One-Handed Axe Attack S... (11), Wand Magic Attack Scroll:... (3), Earring Crit. Damage Scr... (3), Overall
Armor LUK Scroll:... (3), Overall Armor DEX Scroll:... (1), Overall Armor INT Scroll:... (1). In every one the price and the
count read, so the name alone dropped it. With the four for-sale icons and the four computed sold ones, all 45 have exactly one
tier (the sold Overall Armor INT row has the computed sold Lesser icon). One Earring Crit. Damage Scr... row with the gold icon
was under the pointer; its description's name, read by eye in the same frame, is "Earring Crit. Damage Scroll: Greater". The Mac
session adds three rows of `tests/test_player_shop.py` `ROWS` (`:61-77` before this change) that read None today and would be named:
capture-20261208-123013 row 2, "One-Handed Blunt Weapon Attack Scroll: Intermediate", 1 for 29,999; row 5, "Overall Armor DEF
Scroll: Intermediate", sold, 19,999; capture-20261208-123018 row 6, "Overall Armor STR Scroll: Greater", 1 for 31,999 (rows
counted from 1).

**Names that do not end in a tier.** 27 of the table's 235 names holding "Scroll" have no tier: AP Reset Scroll, SP Reset
Scroll, Return Scroll - Nearest Town and the eleven Return Scroll to ..., Life Scroll, Ancient Scroll and its three pieces,
Eos Rock Scroll, Orbis Rock Scroll, Pet Ability Transfer Scroll, Myen's Ward Scrolls, Scorched Arcon Scroll, Scroll Crafting
Catalyst, Scroll of Secrets, Tongue Twister Scroll, Treasure Scroll. Their pictures are their own, and none begins like a
tiered scroll. 17 other names hold ": " (Black Sack: Mano, Omok Piece: Slime, Cashier: Teddy Bear Clerk ...); the rule leaves
them alone (Design).

**The item table carries no picture.** `leafpeek/tables/items.json` keeps only ID, name, category, sub-category and whether it is
sold for cash, so it cannot show which scrolls share a picture.

### Other places that shorten names

- **NPC shop** (`leafpeek/builtin/shop.py`): the game shortens its names too (`ShopItem.name`, `shop.py:49`); the reader keeps
  the shortened text and looks it up with `items.named` (`:166`), which takes only whole names, so a shortened row has no ID
  (`docs/capabilities/reading/shops`). Its rows show the same slot (`slot`, `:146-149`). None of the measured frames shows an
  NPC-shop row of a shortened scroll.
- **Inventory** (`leafpeek/builtin/inventory.py`): shows no names, only pictures, named through `pictures.json` (`:65-83`). A
  tier icon gives only the tier, never which scroll, so it names nothing there.
- **Gain messages** (`items.identify`, `items.py:94-101`): a shortened name there has no icon beside it.
- **Descriptions**: the name line is never shortened; it is read whole or not at all.

So the player shop is the only place where an icon can settle a shortened name and pictures show it happening.

## Goals

1. A player-shop row whose shortened name could be several items is read, with its full name and its ID when the name has one (ten Lesser names have two IDs each, so none), when every candidate is
   "<kind> Scroll: <tier>" of one kind with a tier among Lesser, Intermediate, Greater and Chaos, and the row's icon is the icon
   of exactly one candidate's tier, for sale or sold.
2. The four for-sale icons are committed as crops of the fingerprint part only (18 x 16, no count, no text, no player), with a
   table giving each its tier, source, date and game build; the four sold icons are computed from them when the table loads.
3. The Mac's three rows are named, and nothing read today reads otherwise. The 45 measured Windows rows are checked by a separate Windows item (criterion 3).

## Non-goals

- A learning tool: the four tiers are all there are, and learning through the reader would learn from its own output (review
  round 1). A fifth icon, or a changed one after a game update, is added by hand from a committed crop.
- Any other "base: ending" family (Black Sack, Omok Piece ...): nothing shows that their icons mean their ending.
- The NPC shop: none of the measured frames shows a shortened scroll row in one, and its rows keep their text without an ID
  already. A later item can use the same icons there.
- The inventory and descriptions: the inventory shows no names; a tier names no scroll alone.
- Changing `items.shown_anywhere` for callers that pass no icon, `items.known`, `identify`, or how covered rows are refused.
- A browser's pictures: the player-shop window is not found in them (`player_shop.py:201-202`).

## Design

### The icon table

`leafpeek/tables/tier-icons/` holds four PNGs, `lesser.png`, `intermediate.png`, `greater.png`, `chaos.png`: the slot's rows 2-17
and columns 12-29 (`items.FINGERPRINT`, `items.py:224`), 18 x 16 pixels, exactly the part `slots.fingerprint` hashes, cut from
the owner's pictures: Lesser, Intermediate and Greater from the Windows rows already committed in
`tests/fixtures/windows/shop-covers` (rows 0, 1 and 2), Chaos from the Mac's capture-20261208-123008 row 6 ("Shoes Speed Scroll:
Chaos"). The icon is the game's art, the same on both systems (the Mac's captures give the same four fingerprints). `leafpeek/tables/tier-icons.json` gives, as design section 11 asks of every table:

```json
{"about": {"source": "the owner's own pictures of player shops, read by LeafPeek (no game file)", "taken": "2026-12-14",
           "game": "client build 697c569e0500f56b6cc53e329dcc57bda728c862 (items.json's), not checked against the pictures' own",
           "sold": "a sold row's icon is computed: (68 * c + 187 * 255 + 127) // 255 per channel"},
 "icons": {"lesser": {"fingerprint": "0255e2739811e37c", "sold_fingerprint": "1bf48ef904801fbc",
                      "from": "tests/fixtures/windows/shop-covers/row-0-...png (Windows; Shoes Speed Scroll: Lesser)", "kinds_seen": ["Gloves Attack", "Shoes Speed"]}, ...}}
```

Loading reads each crop, checks that its fingerprint and its computed sold fingerprint are the ones the table states (a mismatch
is an error, so a changed crop cannot pass silently), and gives fingerprint to tier for the eight. The pictures are the game's
art, not text the system draws, so the table holds no font set.

### Reading a row by its icon

`items.shown_anywhere(shown, icon=None)` gains an optional fingerprint. With it, when the shortened text could be several
names, it takes every name beginning with the shown text (all of them, not two per category) and names the row when:

1. every candidate is "<kind> Scroll: <tier>" with one and the same kind and a tier among the four;
2. the icon is one of the eight;
3. exactly one candidate has the icon's tier.

Otherwise it returns None, as now. A whole name, or a shortened one that only one name fits, is found as now, whatever the icon.
`_row` passes the fingerprint of its slot (the slot it counts, `player_shop.py:286-287`), for sold rows too.

A covered icon (the pointer, a description) changes the fingerprint, so the row stays dropped.

### Records

`docs/items.md` says that equipment scrolls are left out of `pictures.json` because every scroll of a tier shares one picture,
and that `leafpeek/tables/tier-icons` names a shortened scroll row in a player shop by its tier's icon. Design section 11 (with
the item pictures) and the player shop's line in section 6.5 say the same in short.

## Acceptance criteria

Every criterion but 3 (now a separate item) is checked by a test on committed crops or on pictures the test draws; the Mac rows of criterion 6 are checked
on the owner's captures (tests marked `owner_data`, skipped where the captures are missing).

New behaviour:

1. `leafpeek/tables/tier-icons/` holds exactly four crops, each 18 x 16; pasted into a slot's fingerprint part each gives its
   table fingerprint (Lesser `0255e2739811e37c`, Intermediate `3cb8aa807af1b781`, Greater `300c00f90de4636f`, Chaos
   `89475af393cad2ab`), and the sold rule gives `1bf48ef904801fbc`, `810d59d04c8da053`, `de6374fdd91c0a77` and
   `19c229d4f69c9e11`. All four sold ones are seen in the game and pinned in the test as observed values (Intermediate and Chaos also checked on committed rows). Every icon entry has `from`, and
   the table's `about` has source, date and game build.
2. Committed real rows read with their tier, ID, count, price and sold: the Mac's "One-Handed Blunt Weap..." (copper red, for
   sale) as "One-Handed Blunt Weapon Attack Scroll: Intermediate", 1 for 29,999; "Overall Armor DEF Scroll:..." (sold) as "...:
   Intermediate", sold, 19,999; "Overall Armor STR Scroll:..." (gold) as "...: Greater", 1 for 31,999; and the whole name "Shoes
   Speed Scroll: Chaos", sold, as before. The STR row with each tier's icon put in its slot reads with that tier, Lesser and
   Chaos included, for sale and (the whole row by the sold rule) sold. Without the icon table, the three shortened rows read
   None, as before this change. Windows rows of every tier, already committed for the Debugger in
   `tests/fixtures/windows/covered` and unread until now, read with the `windows` font set: ps-184227 row 3 "Overall Armor LUK
   Scroll: Lesser" (100,000), ps-t5 row 1 "Overall Armor STR Scroll: Intermediate" (410,000), ps-184311 row 3 "Earring Crit.
   Damage Scroll: Greater" (59,999), ps-184020 row 4 "Earring Crit. Damage Scroll: Chaos" (249,999); that file's expectations
   (`crops.json`, `tests/test_remembered_on_real_pictures.py`) change with them.
3. All 45 measured rows: waits for a Windows session, as a separate item (blocked by this one; "Changes on the Mac before
   implementing"): their recordings are only on the Windows PC. It commits the list of the 45 (recording, frame, row,
   expected name; no crop), checked against those recordings where present (`owner_data`), and crops of a sold Lesser and a
   sold Greater row. Not part of this item's acceptance.
4. A newly named row reaches the Market Analyzer: the reading of a window holding the committed STR row, shown to the plugin
   through the test `Game` of `tests/test_market_analyzer.py`, is stored as a listing of "Overall Armor STR Scroll: Greater"
   with its ID and 31,999; a later visit of the same shop with the same row sold (the whole row by the sold rule) counts one
   sale.
5. `items.shown_anywhere("Overall Armor DEX Scroll:...", icon)` gives Intermediate for the Intermediate icon and for the sold
   Intermediate icon; None for an unknown icon; and None when a test table makes two candidates share the icon's tier, when a
   candidate of another kind begins with the shown text, or for a "base: ending" family outside the four tiers ("Black Sack:...",
   any icon).
6. The Mac's three rows read as named in the Measurement; `ROWS` in `tests/test_player_shop.py` is updated to expect them.

Must not change (regression guards, passing before and after; kept in their own test functions):

7. A covered icon leaves the row unread: each of the pointer's seven hand forms (`tests/fakes.py` `HAND_FORMS`), the real
   hand's piece of `row-2-hand-over-price-end.png` (`tests/test_shop_covers.py` `hand_fragment`) and the description's columns
   of `row-3-description-over-row-end.png`, pasted over the STR row's picture one pixel apart wherever they overlap the
   fingerprint part, give a slot whose fingerprint names the row None or Greater; one placement per cover is read through
   the whole reader too. As the lookup is by exact fingerprint, this guards against a later change to near matching rather
   than finding anything today.
8. A whole name, and a shortened one only one name fits, read as before whatever icon is in the slot (another tier's
   included): the `tests/fixtures/windows/shop-covers` rows read as `CROPS` there says, and with each tier's icon in their slot
   give the same name and ID (the count beside another picture may be left unread).
9. Every other row of `ROWS` reads as before.
10. The test suite passes, `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` reports 0 errors.

## Risks

- **An icon shared with an unseen kind's other tier.** If some kind's Chaos scroll had the Greater picture, its shortened row
  would be named Greater, a wrong name. Checked on 2026-12-14 (plan step 7, with the owner's approval): OSMS's pictures of
  all 218 IDs of the 208 equipment scrolls fall into exactly four pictures, one per tier, each holding all 52 kinds; no
  picture is shared by two tiers and no tier has two. Seen in play as well: 16 of 52 kinds on Windows and 8 more on the
  Mac. The risk left is a game update that changes this, which gives unknown fingerprints (below).
- **A game update** that redraws the icons gives unknown fingerprints: the rows are dropped again, never misnamed. The table's
  game build says what was checked.
- **The sold rule** is exact on three tiers' pairs, and the computed sold Chaos icon is the one the Mac's capture-20261208-123018
  shows. If a later picture showed otherwise, such a row would stay dropped, never misnamed.
- **A cover over the icon only.** The row stays dropped (criterion 7).
- **Selected or lit rows.** No picture shows a player-shop row lit or chosen; if the game tints the slot then, its fingerprint
  differs and the row stays dropped.
- **Order with the table refresh.** This item lands first. The refresh item
  (2026-12-14-bring-the-item-and-map-tables-up-to-osms-s-current-files-after-the-scroll-icon-item-and-before-the-scroll,
  blocked by this one and blocking the scroll-price item) updates the tables (2,353 to 2,451 records; 208 to 218 scrolls, two
  of which share a name) and then re-runs this item's criteria 4 and 5 (criterion 3 is the separate Windows item).
  A new scroll that shares a kind's beginning but is not one of the four tiers, or two scrolls sharing a name, make that kind's
  rows fall back to None under rule 1 until checked.

## Changes after review round 1

- Dropped the `tier-icons` command, its capability and its docs (it would learn from the reader's own icon naming).
- The sold icons are computed by an exact rule; only four for-sale crops are committed.
- The rule applies to the four scroll tiers only, not to any "base: ending" family.
- The Mac's three rows in `ROWS` are the Mac's real-pixel check; the deferred Mac dry run and the Mac gap are gone.
- Criteria for Chaos and Lesser rows, the 45 rows, the Market Analyzer's storage and realistic covers; regression guards apart.
- Provenance in the table; the shared-icon risk with its evidence and an audit step; the NPC-shop wording; section 11 for the
  records; the order with the table refresh.

## Changes on the Mac before implementing (2026-12-14)

The Windows session stopped after review round 2 (Codex and the Mac session accepted the spec and plan once plan step 7
recorded the OSMS audit, which bc33103's plan already does). Its recordings are on the Windows PC only, so the Mac session:

- cut the four icons from pictures it has: three from the Windows rows already committed in `tests/fixtures/windows/shop-covers`
  (same fingerprints as the Measurement's), Chaos from the Mac's capture-20261208-123008;
- found that the Mac's capture-20261208-123018 shows a sold Chaos row whose icon is the computed one, so all four sold icons
  are seen, and that the sold rule gives a sold row's ink and background too;
- replaced the Windows rows of criteria 2 and 4 with the Mac's real shortened rows (no player name, title or seller in them),
  plus the real STR row with each tier's icon put in;
- moved criterion 3 (the list of the 45 Windows rows) and real crops of sold Lesser and Greater rows to a separate item for a
  Windows session, blocked by this one, so the table refresh is not held up by Windows;
- found, through the full suite, that the Windows crops already committed for the Debugger (`tests/fixtures/windows/covered`)
  hold 22 shortened scroll rows, of all four tiers, that were unread and now read; their expectations are updated and four of
  them, one per tier, are criterion 2's Windows rows;
- in criterion 7, used the hand forms the tests already have: `white_hand` and `tests/fixtures/pointer-hand.png`, which the
  round-1 text named, do not exist.

The adversarial spec reviewer read this revision (2026-12-14, verdict: proceed with notes; no way to name a wrong tier found).
Taken: the stale line references and wording above; "ID when the name has one" (ten Lesser names have two IDs); the Mac's three
dropped rows' tiers marked as expectations, not evidence, and removed from `kinds_seen`; a literal-against-literal test
assertion dropped; the refresh item's request no longer waits for criterion 3; the Windows item also commits a sold Lesser and
a sold Greater row. Left for the refresh item: whether its "208 to 218 scrolls" counts names or IDs (today's table already has
218 IDs under 208 names).
