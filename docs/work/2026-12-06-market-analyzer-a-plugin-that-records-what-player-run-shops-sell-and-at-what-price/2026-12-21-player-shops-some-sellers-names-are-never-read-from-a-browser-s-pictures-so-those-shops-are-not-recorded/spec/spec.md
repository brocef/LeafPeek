# Spec: Player shops: read a seller's name that the seller's own character partly covers

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/reading/player-shops` | Partial | Partial | a seller's name with something over part of it is read when only one name fits what is still in view; its Gaps say what stays unread |
| `leafpeek.capabilities/plugins/market-analyzer` | Partial | Partial | its Gaps no longer say that no unreadable seller was seen; they say why some shops stay unrecorded, and about how many |

No taxonomy terms change.

## Problem

The names are ordinary. **Something is drawn over them.** The game draws the seller's character above the name box, and what the
character holds or wears can hang down over the name.

`_only` (`leafpeek/builtin/player_shop.py:353`) returns None when any pixel of the box is neither the name's white nor the box's blue.
All 16 unread pictures of 2026-12-19 stop there, before any letter is looked at.

| Shop | Pictures unread | What is over the name |
|---|---|---|
| 1 | 3 of 3 | a bag over the top row, and a moving sparkle over two letters near the end |
| 2 | 4 of 4 | a moving sparkle: from 1 pixel above the letters to parts of 3 letters |
| 3 | 2 of 2 | the corner of a held weapon, over the top of the last letters |
| 4 | 1 of 7 | the mouse pointer; the other 6 pictures read |
| 5 | 6 of 6 | the same kind of weapon, over empty box right of the name; no letter is touched |

None of the causes the request lists is there: no letter LeafPeek lacks, no I and l that cannot be told apart, no letters that touch,
no colour changed by the browser's blur.

### The game's own pictures

The same shops would go unread there. The rule is the same and the colours must match exactly. Ten made-up names, drawn with the Mac's
and the Windows letters under a cover shaped like the weapon's corner, all read None today.

### How common it is

- **By shop: 4 of the 64 sellers** in the pictures of 2026-12-19, about 1 in 16. It depends on what the seller's character wears, not
  on the name.
- **By letters: none.** The 110 sellers known (51 in a copy of the owner's database, 60 in the pictures, 1 in both) all read, in both
  sets of letters, when nothing covers them. Both sets have every letter and digit (a capital I is read as l).
- The database cannot show how often it happened before: an unread seller leaves no record there, and the reader's log does not count
  covered names.
- The recordings show too few sellers to say (11 when they were measured for the item of 2026-12-10).

### What the item of 2026-12-10 decided

`2026-12-10-player-shop-reader-sellers-whose-names-hold-letters-…` found every seller read in 1,404 pictures, and decided:

- **No stand-in seller** (one fixed name for all): different shops would be compared with each other, and give sales that never happened.
- **No fingerprint of the name's pixels**: it cannot be shown as a name, cannot tell the player's own shop, and breaks when a pixel changes.
- Names that match no text are counted in the log. Covered ones are not, since the pointer covers the box often.

Its reasons still hold. Its count does not: it had 11 sellers, and none wore anything that reaches the name.

## Goals

1. A covered seller's name is read when exactly one name fits all that is certainly in view, from the game's own pictures (both sets of
   letters) and from a browser's.
2. The reading is the same text as the uncovered name gives, so that the shop keeps one identity.
3. When two or more names fit, or none, the seller stays unread, as today.
4. The records say what is still not recorded, and why.

## Non-goals

- Recording a shop whose seller stays unread (Design, "Options weighed").
- Changing `visits.py`, `store.py`, or the form of the `player_shop` value.
- Reading a covered title or row in this way. Their text is not centred, so far less is known of what is hidden.
- Joining what several pictures show of one name. It read no further shop of the 5.
- Gathering a shop's rows from pictures where the seller is unread. In shop 2 the seller reads in 1 picture of 4, so only that
  picture's rows are recorded (`visits.py:294`).

## Design

### The rule

It is used only for the seller's box, and only when some pixel there is neither the name's white nor the box's blue. A box in plain view
is read exactly as today.

1. **Sort the pixels.** Each is certainly the name's ink, certainly the box's background, or not certain.
2. **Not certain** are:
   - every pixel of another colour (the cover);
   - white joined to the cover, directly or through other white, since a cover can have white of its own (the pointer's hand does);
   - every pixel beside one of these, diagonals included.
3. **Try every name** the font can draw where the game would centre it. A name fits when it has ink at every certain ink pixel and none
   at any certain background pixel.
4. **Exactly one fits:** that is the seller, passed through the same capital I step as an uncovered name (`with_capital_i`, or l where it
   cannot choose). Otherwise None.

The true name always fits, unless the cover has a pixel that passes for the name's white or the box's blue. So when only one name
fits, it is the true one.

### Only letters and digits

The names tried hold letters and digits only. All 110 known sellers do, with 4 to 12 characters.

That the game allows nothing else is an assumption. Without it, shop 3 has four fitting names and stays unread. A name with a sign in
plain view still fits nothing, so it is not read wrongly. A name in plain view may hold signs, as today.

### Closer limits in a browser's pictures

`_restored_lines` takes a pixel for the box's blue within 6 in brightness and 40 in each channel (`player_shop.py:132`). Dark parts of a
character's clothes pass that, and can rule out the true name. With those limits, 137 of 22,954 made covers gave a **wrong** name.

So, for this rule alone, the pixels are sorted from the browser's own colours with closer limits:

| | Largest seen (60 shops) | Limit |
|---|---|---|
| Background, brightness | 1.5 | 2 |
| Background, each channel | 12 | 16 |
| Ink, brightness | 2.7 | 4 |
| Ink, each channel | 9 | 12 |

A pixel past the limits is only "not certain", so limits that are too close cost a reading and never make a wrong one. In the game's own
pictures the exact colours stay as they are.

### What it gives

Tried in a script, with nothing built:

| Tried on | Read rightly | Unread | Wrong |
|---|---|---|---|
| The 5 shops | shops 2, 3 and 5 (9 of the 16 pictures) | shops 1 and 4 | 0: every white pixel in view is the name's, and every pixel of the name not in view is under the cover |
| Parts of 60 real characters laid over other shops' names, browser: 22,954 covers | 2,597 | 20,356 (1 more had no cover in the box) | 0 |
| The same covers, the game's own colours | 2,607 | 20,347 | 0 |

Those covers are far larger than real ones. With the shapes of the real covers over all 110 known names, 43% to 47% read under the
weapon, 58% to 80% under shop 2's sparkle, and 1% to 2% under shop 1's bag and sparkle.

So 3 of the 4 shops never read would be recorded, though the 110 names suggest nearer 4 in 10 over many shops. Unread shops would fall
from about 1 in 16 to somewhere between 1 in 25 and 1 in 60.

It takes under 1 ms on average, 19 ms at most in 3,000 made covers, and nothing when the box is in plain view.

### Options weighed

**A. Learn what is missing.** Nothing is missing. Rejected.

**B. Read the name from what is in view (chosen).**
- The player gains the whole shop: its prices, its sales, and the deal labels on the game.
- Stored wrongly: a wrong name, only where a cover's pixel passes for the name's white or the box's blue and one other name fits what is
  left. None in the trials.
- Changes: `player_shop.py` only. `visits.py` and `store.py` stay as they are.

**C. Keep the certain part as an unsure name that never joins another seller's visits.**
- The player gains prices, and a partial name on the page. No sales, since nothing says that two visits are of one shop.
- Stored wrongly: the shop is counted again at each visit, so one shop seen three times passes for the 3 shops a usual price needs
  (`prices.py`, `ENOUGH_SHOPS`).
- Changes: a new field in the reader's value, visits without an identity in `visits.py`, a mark on each visit in `store.py`, and every
  place that compares sellers in `prices.py`. Rejected: it costs more than D and gives little more.

**D. Record the prices with no seller.**
- The player gains prices for market values, and labels. No sales.
- Stored wrongly: the same shop counted twice (once with its seller, once without), and the player's own shop taken for another's.
- The title does not settle it: 2 of 58 titles in the pictures, and 4 of 41 in the database, were used by more than one seller. 7 of 63 visits in the database
  have no title.
- Changes: `visits.py` must keep such visits apart and drop one once its seller is read. `store.py` has `seller text not null`, and
  `previous` must never match such a visit. `prices.py` must count such shops at most once. Not now: after B it would serve at most about 1 shop in 25.
  It can be its own item if the owner wants those shops.

### What is needed from the owner

Nothing, so there is no collection task. Everything can be built and tested from made-up names and the pictures already taken.

## Acceptance criteria

Made-up names only. "The wedge" is a cover of colour (40, 140, 240) over these columns of the seller's box, by row: 0: 56-73, 1: 60-73,
2: 63-73, 3: 67-73, 4: 70-72.

1. With each set of letters, in the game's exact colours, "Marbozz", "Grimoak", "Tobble9" and "Wilterna" under the wedge each read as that name.
2. "Sunnyvale", "Oakenleaf", "Bobbinet" and "Quillfern" under the wedge read None, with both sets.
3. "Marbozz" with columns 20 to 64 covered in all 11 rows reads None.
4. "Vl" with a cover that touches no letter reads "Vl", and "VlP" reads "VIP": the same as uncovered.
5. A test lays the pointer's hand, in each of its forms, at every place where it reaches the box, over at least 5 made-up names, with
   both sets of letters. Each reading is the true name or None, and at least one is the true name.
6. A test sends covered names as a browser does, from both systems and at the four starts (`tests/test_player_shop_browser.py`), with
   covers that include dark ones near the box's blue. Each reading is the true name or None. One case is "Tobble9" with columns 46 to 58
   coloured (40, 140, 240) in row 0 and (50, 50, 50) in row 1: with the limits of `player_shop.py:132` in place of the closer ones it
   reads "Tobbie9", so the test fails then.
7. `test_a_seller_with_anything_over_it_is_not_read` becomes: the reading is None or the uncovered one. Every other existing test of
   `tests/test_player_shop.py` and `tests/test_player_shop_browser.py` passes unchanged.
8. `tools/measure_browser_player_shops.py` on the three folders `player-shops-20261219-*` counts 488 sellers read in 495 pictures, where it counts 479
   today. The 479 read as before.
9. The two capability records, the comment above `SELLER` and the module's text in `player_shop.py`, `docs/design.md`,
   `docs/compatibility.md` (the player shops row) and a release note say what now reads and what does not.
10. No file in the repository holds a real seller's name. `check-rules` and `tcw validate` pass.

## Risks

- **A cover with the box's own blue, or white that joins no other colour.** It cannot be seen as a cover, as today. If it also leaves exactly one other name, a
  wrong seller is stored. None was seen in the trials, but they cannot prove it never happens. Such a name would nearly always be
  nobody's, so its shop would stand alone and join no other's sales.
- **Few real covers.** Four characters' and the pointer's were seen, all from Chrome on Windows with its pixels lined up. The game's own
  pictures and a Mac's browser rest on made ones.
- **A name with a sign in it, hidden by the cover.** It could be read as another name if the game allows signs. None of 110 has one.
- **The figures for "how common" rest on one evening** in the Free Market.
