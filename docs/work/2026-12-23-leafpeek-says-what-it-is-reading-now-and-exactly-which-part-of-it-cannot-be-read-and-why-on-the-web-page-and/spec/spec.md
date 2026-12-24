# Spec: LeafPeek says what it is reading now, and which part cannot be read and why

`MA` stands for `leafpeek/plugins/market_analyzer`. Lines are those of commit f601c64c.

- **Hover:** the mouse rests on an item, and the game shows the box with its details, the *description*.
- **Check:** LeafPeek read a piece's stats under the mouse and knows which row of the shop they belong to (`docs/design.md`, "Checks of equipment").
- **Reason:** a fixed code with a few facts, such as `row_covered`. **Words** are made from it in one place.

## Capability changes

- New: `leafpeek.capabilities/host/reading-now`: a player sees which part is being read, what fails and what to do.
- Changed: `plugins/market-analyzer` (the item under the mouse), `extensions/readers` (a reader can say which part failed), `reading/item-descriptions`, `apps/displays`, `apps/overlay`, `tools/plugins-web-page`, `official-web-app/plugin-pages`.
- New term: `leafpeek.taxonomy/unread-part`.

## Problem

### What the owner sees

In a player's shop the details of a hovered item often "cannot be read". The page then says `not checked` or `hover to check` (`MA/page.py:57-59`), and nothing else.

### What the pictures show

Measured on 2026-12-23 with today's code on the 495 pictures that Chrome on Windows sent at 2560 × 1440 on 2026-12-19 (`browser-check/player-shops-20261219-*`). A player's shop is open in all of them.

**The description itself nearly always reads.** 293 pictures show one.

| Part | Read | Not read |
|---|---|---|
| The box | 291 | 2, both the same ring, whose name stands on two lines |
| The name | 287 of 291 | 4 |
| Stats, requirements and jobs of pieces that show stats | all but 4 | 4, each time "Knockback Chance", whose "%" is not learned |

- No box was missed: a search by the box's colour alone found one in all 293, and none in the other 202.
- Of the 4 names, 3 have a pixel or more of the first letter under the pointer's hand. The fourth, "Storage Room 5-slot Coupon", reads in two halves but not whole; the gap before the "5" is the likely cause *(assumption)*.

**What fails is finding the row.** These are the hovers over other players' lists, of pieces that need a check. The pictures came 0.5 seconds apart (median; 1.3 on average), and the owner moved on quickly. So they were counted twice: as recorded, and with each picture seen twice, as if the mouse had
rested a little longer.

| What became of the hover | As recorded | Each picture twice | Passes by itself? | Can the player help? | Open item? |
|---|---|---|---|---|---|
| Check made | 1 | 39 | | | |
| Seen at one place in one picture only | 80 | 4 | yes, if the mouse rests | hold it still | no |
| **The row under the mouse was not read within 3 seconds** | 4 | **36** | seldom: 3 of the 36 | move the mouse off the list | no |
| The box is at the picture's edge | 8 | 8 | no | move the shop's window | no |
| Not certain which of two rows | 0 | 6 | no | move within the row | no |
| The mouse is on no row | 1 | 2 | | | |
| The stats did not read | 0 | 1 | no | no | no |
| Fits no row | 0 | 1 | no | no | no |
| **All** | **94** | **97** | | | |

- **Why the row is not read:** the hand and the description lie on it, in 37 of the 39 missing rows. LeafPeek waits for the row to come free. The player hovers the next item, scrolls or closes the shop first.
- **In 18 of the 36** the row had been read just before the hover. The rule refuses such a row (`MA/hovers.py:4-5`).
- **In 9 of the 36** the page of the list was not known either, since something hid the scroll bar. Then moving the mouse off the list does not help that hover; the item must be hovered again.
- **The mouse moved a little:** 21 hovers lasted more than one picture as recorded. In 14 of them the mouse only moved within the same rows, and the rule wants the very same point twice (`MA/hovers.py:177`).

**LeafPeek's own captures** hold 10 pictures with both a player's shop and a description, all on the Mac at the interface's normal size. All 10 read in full. Sent as a browser sends them, all 10 fail: at normal size a browser's picture is refused as a whole (`builtin/descriptions.py:855`).

### What the pictures cannot show

- **Nothing of the owner's evening is stored.** The site keeps no picture and no reason, so which of these causes they met is not known.
- The pictures were taken to test the reader. The shares above are not those of ordinary shopping.
- `tasks/shop-hovers-browser-windows.yaml` asks for three minutes of ordinary shopping, seen by Chrome and by LeafPeek at once.

### Why nobody is told

| Place | What is lost |
|---|---|
| `MA/main.py:96,516,634` | Three of the causes have words already ("Move the mouse off the list to read the row"). They go to the overlay's panel only, and there for 38 of the 58 hovers without a check. **The web page never gets them** (`web_panel`, `:433`) |
| `MA/hovers.py:248-252` | A hover seen once, or whose mouse moved, has no reason at all |
| `builtin/descriptions.py:870` | A name that does not read makes the whole description `unreadable`. `_equipment_lines` gives None for any line that fails, and not which |
| `builtin/descriptions.py:792-796` | `covered` is also said when nothing covers the box, as with a name on two lines. **That reason is untrue** |
| `engine/analysis.py:298-305` | One reason for each reader, the first. A panel that was not found has no area, so its reason goes nowhere |
| `engine/state.py:167` | The game state keeps values and drops every reason |
| `host/host.py:294` | The view gives an area's place, not its reason |
| `extend.py:96-113` | `Reading.none(reason)` holds one free word: no part, no place, no facts |

## Goals

- A player sees, on the page and on the overlay, what is read of the item under the mouse, what is missing, and what to do.
- Every reason is true. Where the cause is not known, the words say only which part does not read.
- Any reader and any plugin, also one of others, can tell its reasons in the same way.
- The Debugger shows the place, the part, the rule and how far the reading came.

## Non-goals

- **Making more hovers count.** The two mends below need an item of their own, since they change which price a piece gets.
- Learning letters ("%", the gap before "5"), and names under the hand (`2026-12-22-descriptions-name-an-item-when-the-pointer-hides-part-of-its-first-letter`).
- The look and place of the overlay's cards and notices (`2026-12-15-redesign-the-overlay-…`).
- Sending reasons with a player's report, and keeping them anywhere.
- Words in other languages.

## Design

### 1. What should be mended rather than told

| Cause | Mend | Effect in the pictures | What it takes |
|---|---|---|---|
| The row was read before the hover, not after | Take the remembered row when the page is known, another row reads now, and no row reads otherwise | 12 of the 36. As a control, 40 hovers whose row was read afterwards: the remembered row was the same in 24, nothing in 16, **another in none** | `MA/hovers.py`, some tests that now ask for the opposite, a review of its own |
| The mouse moved within its row | Two pictures count when both give the same one row and the same numbers | Up to 14 of 21 | the same file. How often it would tie a wrong row was **not measured** |
| "Knockback Chance" of bows and crossbows | Learn the "%" | 4 pictures; every bow | exact captures of two such pieces on Windows |

**Decision:** the first two become one item, right after step 1. Until then the player is told, and the words stay right afterwards for the hovers that remain.

### 2. What a player sees

**On the web page,** the Market Analyzer gets a section "Under the mouse", above "Shop open now". It stands there as long as a shop is open, so that nothing jumps. **On the overlay,** one line in the Market Analyzer's panel takes the place of today's hint. It is there only when something is missing.

The six cases, all from the pictures:

```
1. All is well (Dark Avenger +10)
   page     Under the mouse   Dark Avenger (+10)
                              LUK 17 (+11), MaxHP 5, Weapon Def. 87 (+4), 0 enhancements left
                              Kept for this row.
   overlay  (nothing)

2. The row was not read (Green Napoleon)
   page     Under the mouse   Green Napoleon
                              DEX 4 (+1), Weapon Def. 22, Accuracy 3 (-1), 5 enhancements left
                              Its row in the list is covered. Move the mouse off the list for a moment.
   overlay  Move the mouse off the list to read the row

3. Two rows it can be (Moonlight Antennae, beside another one)
   page     ...               Not sure which of two rows this is. Move the mouse up or down within the row.
   overlay  Not sure which row: move up or down within it

4. The box is at the screen's edge (Blossom Antennae)
   page     ...               The details are at the screen's edge, so the row is not certain.
                              Move the shop's window further up or to the left.
   overlay  At the screen's edge: move the shop away from it

5. A line of the stats does not read (Heckler, a crossbow)
   page     Under the mouse   Heckler
                              Its stats do not read, so they are not kept.
      from step 3 on          "Knockback Chance" does not read, so its stats are not kept.
   overlay  Heckler: its stats do not read

6. The name does not read, the stats do (the hand on the first letter)
   page     Under the mouse   Name not read
                              STR 11 (+1), Weapon Def. 105 (-1), 10 enhancements left
                              Move the mouse a little, so that the hand is off the name.   (from step 3 on, and only
                                                                                           where the hand was found there)
   overlay  The item's name does not read
```

**The scroll bar was hidden** (9 of the 36 hovers of case 2): `The shop's scroll bar is covered, so the row is not certain. Move the mouse off the list, then hover the item again.` On the overlay: `Scroll bar covered: leave the list, hover again`.

**At the edge** is said only where a row that is read can be the item's, or a row in sight is not read. Otherwise the item can be one of the player's own inventory.

With no description in sight the page says `Hold the mouse on an item to read its details.` A mouse that moves in every picture gives `Hold the mouse still for a moment.`

**When a line comes and goes.** One helper decides it, by the pictures' own times:

- A reason is shown once it has held for 1 second and in 2 new pictures. A picture that is sent again is no new one.
- Good news (`Kept for this row`) is shown at once.
- A line stays until another reason has held as long, or for 2 seconds after the box has closed.
- One line for each subject. The nearest to the player's goal wins: what the Market Analyzer says of the hovered item stands in place of what the reader says of it.

### 3. How reasons travel

**A reader** says which part failed, beside what it read:

```python
Unread(part="stat", code="letters_unknown", facts=(("line", 4),), place=(8, 190, 216, 11))
```

- `Reading` gets `unread: tuple[Unread, ...] = ()`, left out of comparisons. A reading can have a value and unread parts. `Reading.none("covered")` stays valid.
- `part` and `code` are words that the reader's extension declares. A fact is a whole number or a declared word. **Anything else raises**, so text read from the game can never be in one.

**The way to the player:**

1. The engine takes the unread parts from the readings before the game state drops them, turns their places into the picture's pixels, and keeps them with the areas (`Looked`, `engine/loop.py:60-68`). This includes panels that were not found.
2. A plugin gets them as a new key `unread` of the state message, and as `State.unread`. **It is not a new field of `Area` or `Value`:** `Area(**a)` (`plugin.py:342`) would raise in a plugin with an older LeafPeek. A message key that is not known is ignored.
3. A plugin tells its own with `@plugin.now`, which gives the same `Unread`. They go in a new key `now` of its drawing, which an older host does not read.
4. The host joins them, applies the times of section 2, makes the words and puts them in the view as `now`: `[{"subject", "code", "tone", "text", "advice"}]`. An older display ignores the key and works as today.

**The words** are in one file, `leafpeek/reasons.yaml`: for each code a sentence, what to do, and a short form of at most 48 letters. Plugins of others declare theirs in `plugin.yaml` in the same form. A code without words says `This part does not read.`

### 4. What the Debugger shows besides

At the place of each unread part an outline, and beside it one line:

```
descriptions > stat, line 4 > letters_unknown   (label read, value not; 3 of 5 lines read)
player_shop > row 1 > covered
```

- For a hover it adds the rule of `MA/hovers.py` that refused it, and since how many pictures.
- It shows each picture as it is, without the waiting times of section 2.
- It is in the group `descriptions`, or the group of its reader.

### 5. Speed

**At most 1 ms a picture** beside the reading, on the desktop and in the browser. Today a picture with a description takes 36 ms (median of 49 on this Mac: status bar, shop and description; slowest 62).

- The readers hand on what they know when they give up. Nothing is searched for a second time.
- One exception: whether the hand lies on the name is asked only after the name failed, and once for each new name line.
- Words are made only when a reason changes.
- **Measured** by `tools/measure_reasons.py`: all 293 pictures with a description, before and after in turns, the best of five runs each. The median and the 95th percentile of the differences must be at most 1 ms. In the browser the same pictures go through `tools/browser_reading`.

### 6. Privacy

- Facts are numbers and declared words. The shop's seller and title, and a character's name, cannot be in them.
- Reasons are never written to a log or a file. The view holds the item's name, as it does today.
- `tests/test_reading_privacy.py` sorts every code and fact, so whoever adds one must choose.

### 7. What belongs to which item

| Item | What belongs there |
|---|---|
| This one | Reasons, their words, the page's section, the overlay's one line, the Debugger's lines |
| `2026-12-15-redesign-the-overlay-…` | Where that line stands and how it looks. Until then it is a row of the panel; after it, a line under the dock that is no notice, since nothing is wrong with LeafPeek |
| `2026-12-23-players-can-report-…` | Sending the codes with a report. Its spec leaves this to a later item (section "Risks"); fixed codes fit its lists of allowed words |
| `2026-12-14-progression-tracker-says-why-…` | Done for one plugin and at qa. Its words move to `reasons.yaml` in the last step |

## Acceptance criteria

Step 1 is 1 to 7. Shops are invented, as in `tests/test_market_checks.py`.

1. Each of the cases 1 to 5 above gives the page's words for step 1 and the overlay's, letter for letter. Case 6 gives `Name not read`, the stats, and no advice.
2. A reason that holds for 0.9 seconds, or in one new picture sent ten times, is not shown. One that holds 1 second in 2 new pictures is.
3. Two reasons that change places with every picture for 10 seconds give one line that never changes.
4. After the box closes, the line is there at 1.9 seconds and gone at 2.1. `Kept for this row` comes with the picture that makes the check.
5. While a shop is open the section "Under the mouse" is always there; without one it is not. On the overlay no line is drawn when a check was made, or for an item that needs none.
6. Which checks are made, and every price, is the same as before step 1: the 495 pictures give the same rows in `checks`.
7. Of the 97 hovers above, with each picture seen twice and before the waiting times of section 2: 27 give `row_covered`, 9 `page_unknown`, 6 `row_unsure` and 1 `stats_unread`. Of the 8 at the edge at least 5 give `edge`, the others `edge` or none. The other 7 without a
   check give `mouse_moved` or none. The 39 with a check give `kept`.
8. `Unread` raises for a text that is not declared, a fraction, and a part or code that its extension does not declare.
9. A name on two lines no longer gives `covered`. Its code is `no_dot`: `The name of this item does not read.`
10. A plugin run with the `leafpeek` of f601c64c, and a page built from it, work with the new host. A new plugin works with that host: it shows no line, and no error.
11. A made-up reader and a made-up plugin of others, with words of their own, show their line on the page and the overlay, with no code of theirs in the host.
12. The Debugger names part, code and place for each unread part of the 4 names, 4 stat lines and 2 boxes above.
13. The limits of section 5 hold. All other readings of the 495 pictures are the same as before.
14. No seller, title or character name of the 495 pictures is in `unread` or `now`.

## Risks

- **The words can be right and not help:** a player who hovers item after item does not want to move the mouse off the list each time. The mend helps there, not the telling.
- **The site shows a section more** for every player with the Market Analyzer on. It stays at three lines.
- **A reason can be true and not the cause.** Where two hold, the one the player can act on is shown; the Debugger shows both.
- **The counts rest on one evening of test pictures.** The collection task will show whether ordinary shopping fails in the same places.
- **One more thing for writers of readers to declare.** It stays optional.

## Questions for the owner

1. **May a row that was read just before the hover count** when nothing else in the list has changed? Recommended: yes. It gives 12 more checks in 97 hovers, and gave no wrong row in the pictures. The price: if that very row changes while the box covers it, the check goes to the old price.
2. **On the overlay, a line only when something is missing?** Recommended: yes. The page always shows what was read.

## For the QA plan (the orchestrator posts it as a comment)

QA plan. Needed: the official site in Chrome on Windows with the game shared at 2560 × 1440, the overlay, and a player's shop with equipment. Not tested: wrong readings, which this item does not change.

1. **Hold the mouse on a piece of equipment.** The page's "Under the mouse" shows its name and stats.
2. **Stay on it.** If the page says that its row is covered, move the mouse off the list. It then says `Kept for this row.`
3. **Move the shop to the bottom of the screen and hover its last row.** Page and overlay say that the details are at the screen's edge.
4. **Hover a bow or a crossbow.** They say that its stats do not read, and which line.
5. **Go quickly over many items.** Do the lines stay calm?
6. **Turn on the Debugger.** Does it say more, and at the right place?
