# Spec: LeafPeek says what it is reading now, and which part cannot be read and why

`MA` stands for `leafpeek/plugins/market_analyzer`. Lines are those of commit f601c64c.

- **Hover:** the mouse rests on an item, and the game shows the box with its details, the *description*.
- **Check:** LeafPeek read a piece's stats under the mouse and knows which row of the shop they belong to (`docs/design.md`, "Checks of equipment").
- **Reason:** a fixed code, such as `row_covered`. **Words** are made from it in one place.
- **A row in question:** one that the mouse can be on, by the place of the box.

Corrected on 2026-12-24 after its review. What the orchestrator decided then is marked *decided*.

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
- Any reader, also one of others, can say which part of it failed.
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

**Decided: none of them is built here, and a row remembered from before the hover does not count.** The review made five shops in which the first mend, as worded above, stores a wrong price:

1. A row was taken out under the box, and an alike piece moved up into its place.
2. The page was turned while the scroll bar was hidden, and the rows above are alike on both pages.
3. The row was last read a minute before, and has another price now.
4. The piece was sold, and another one was put up at another price.
5. The player's own inventory lies over the list, with a piece of the same name just there.

**The first mend becomes an item of its own later,** under these conditions:

- The row was read at most 3 seconds before the box opened.
- No other row of that name is known, and every row of the page was read.
- The tie is made only when the wait ends, with the scroll bar read again on the same page.
- No other window lies there.
- Its first test: these five shops at every height of the mouse, with no wrong record.

**The second mend** (the mouse moved within its row) is a change of its own too. Both pictures must read the row themselves.

### 2. What a player sees

**On the web page,** the Market Analyzer gets a section "Under the mouse", above "Shop open now". It always has four lines: the name, the stats, what is, and what to do. A line with nothing to say is blank.

- **It never changes its height** (since the review of the built step). It had one line to three, and the tables below moved up 2 seconds after the box closed, while the player may be about to click a row. A sentence has
  a line of its own, so that it does not break in a window of ordinary width; in a very narrow one a long line still does.

- It always has its place, also while no shop is open. The first draft let it come and go with the shop. Then the sections below it would change their places, and the web page would close every row the player had opened (`docs/plugins.md`, "UI parts").
- Without a shop it says `No player shop in sight.`, or `The seller's name is not read, so nothing is kept.`
- With no description in sight it says `Hold the mouse on the right end of a row to read its item.` There the row itself reads in most hovers (the table below).

**On the overlay,** one line in the Market Analyzer's panel takes the place of today's hint, in the group `checks`. It is there only when something is missing (*decided*).

**The reasons and their words**

| Code | On the page | On the overlay |
|---|---|---|
| `kept` | Kept for this row. | nothing |
| `row_covered` | The shop's row at this place cannot be read now. Move the mouse off the list for a moment. | Move the mouse off the list to read the row |
| `page_unknown` | The shop's scroll bar could not be read, so the row is not certain. Move the mouse off the list, then hold it on the right end of the row. | Leave the list, then hold the row's right end |
| `row_unsure` | Not sure which of two rows this is. Move the mouse up or down within the row. | Not sure which row: move up or down within it |
| `edge` | The screen's edge may have moved the details, so the row is not certain. Move the shop's window further up or to the left. | Near the screen's edge: move the shop away |
| `mouse_moved` | Hold the mouse still for a moment. | Hold the mouse still for a moment |
| `stats_unread` | Its stats did not read, so they are not kept. | Heckler: its stats did not read |
| `stats_unfit` | Its stats, as read, fit no such item, so they are not kept. | Heckler: its stats fit no such item |

- **The words are true while the box is open and for the 2 seconds after.** So they say "could not be read" and not "is covered": a row can also be unread with nothing on it, and an item of the player's own inventory has no row at all. And the reader takes a box for one at the edge rather than wrongly not, so the edge "may have" moved it.
- A name that is too long for the overlay's 48 letters is left out: `Its stats did not read`.

**When each is said.** All of them only for a piece that needs a check, and only where a row in question can be the hovered item: it reads as that item, or was read as it, or was never read. Otherwise the item can be one of the player's own inventory, and no reason is given.

1. **Every row it can be of is checked already:** no reason, as today. A hover that belongs to such a row says `kept`, if that check has the numbers shown.
   With other numbers it is of a piece that stood there before, and `mouse_moved` is said while the mouse moves.
2. **`stats_unread`, then `stats_unfit`,** come before all others. Whatever the player does about the row, nothing would be kept.
   - `stats_unread`: a number did not read. Not for a name that an item without stats has too (Hero's Gladius is a sword and an Etc item), unless a number such as (+6) stands behind it.
   - `stats_unfit`: they read, and are not those of an item of that name in the tables.
3. **`edge`:** the box was moved by the edge, and the hand does not say where the mouse is. An edge moves a box only up and to the left, so only the rows level with it or below, and not left of it, are in question.
4. **`kept`:** the hover belongs to one row, and that row counts as checked. It is asked of the row and not of the tie: with alike rows and an unknown page a check is made, and the row still says `hover to check`. That gives `page_unknown`.
5. **`row_unsure`:** two rows are in question, and the pairing rule cannot choose, or one of the two reads as the item and the other does not read.
6. **`row_covered`:** a row in question is not read, and LeafPeek waits for it.
7. **`page_unknown`:** the same while the page is not known, since LeafPeek does not wait then.
8. **`mouse_moved`:** the same numbers as in the picture before, with the box at another place, and none of 1 to 7 that holds there too.

**No reason where the advice would do nothing** (since the review of the built step):

- **A row that did not read in the last two pictures of its page without a description** does not read with the mouse away either. It gives no reason, and none for the row beside it that waits for it too.
- **The scroll bar, in the same way:** no `page_unknown` where it did not read in the last two pictures without a description.
- **While the page is not known, the rows of the page before count as known,** until a row reads otherwise or the page has another number of rows. So a piece of the player's own inventory over rows of other items gives
  no reason, at the edge neither. Where one of those rows has a check with the numbers shown, and all it can be of are checked, nothing is missing.

**The right end of the row** is the advice that works where the whole list is covered, as with the first row. There "hover the item again" fails each time. The box begins 6 pixels to the right of the mouse, so at the right end it lies beside the rows. In the 495 pictures:

| The mouse, from the left of the shop's window | Hovers | Its own row read |
|---|---|---|
| under 150 pixels | 78 | 3 |
| 150 to 179 | 102 | 67 |
| 180 and more (a row ends at 204) | 36 | 33 |

**The cases, from the pictures**

```
1. All is well (Dark Avenger +10)
   page     Under the mouse   Dark Avenger (+10)
                              LUK 17 (+11), MaxHP 5, Weapon Def. 87 (+4), 0 enhancements left
                              Kept for this row.
   overlay  (nothing)

2. The row was not read (Green Napoleon)
   page     Under the mouse   Green Napoleon
                              DEX 4 (+1), Weapon Def. 22, Accuracy 3 (-1), 5 enhancements left
                              The shop's row at this place cannot be read now.
                              Move the mouse off the list for a moment.
   overlay  Move the mouse off the list to read the row

3. Two rows it can be (Moonlight Antennae, beside another one): row_unsure
4. The box is at the screen's edge (Blossom Antennae): edge

5. A line of the stats does not read (Heckler, a crossbow)
   page     Under the mouse   Heckler
                              Its stats did not read, so they are not kept.
      from step 3 on          "Knockback Chance" did not read, so its stats are not kept.
   overlay  Heckler: its stats did not read

6. The name does not read, the stats do (the hand on the first letter)
   page     Under the mouse   Name not read
                              STR 11 (+1), Weapon Def. 105 (-1), 10 enhancements left
                              and the reason, where one of the above holds
```

A piece whose stats did not read and that has no reason says `Stats not read` in the second line.

**Said since the review of round 3**

| What | On the page | On the overlay |
|---|---|---|
| The last line that every description has was not found | Not all lines of its stats read, so they are not kept. | Heckler: not all lines of its stats read |
| Nothing of the worn item's box reads | nothing | nothing |
| Nothing of the hovered item's box reads, in one picture | nothing; the item before is gone | nothing |
| The same in two pictures that follow each other | `Name not read` and why | its short form |

A browser can send parts of a picture, and none of them looks for a box of which nothing reads. Such a picture takes the box away. So where whole pictures and parts take turns, no sentence comes, and none comes and goes.

**When a line comes and goes**

- **It comes with the second picture** of the hover, since every reason needs two. There is no wait after that.
- **It belongs to its item.** With the first picture of another item, or of the same item over other rows, it goes at once. So one item's sentence never stands under another's name.
- **`Kept for this row.` goes as soon as the row has that check no more,** as when the next picture's scroll bar shows another page.
- **While the mouse moves over the same item and rows,** `row_unsure`, `page_unknown` and `kept` stay, and `row_covered` as long as LeafPeek waits for that row.
- **After the box has closed** the name, the stats and the line stay for 2 seconds. Two lines go sooner: `mouse_moved` at once, and `row_covered` when LeafPeek no longer waits.
- **After the player did as told,** the box is closed. When the check is made then, `Kept for this row.` comes with that picture and stays for 2 seconds. It comes too when the row reads only after the 2 seconds, unless another item was hovered since.
- A picture that a browser sends again changes nothing. An open box stays open.

**Ten items hovered quickly**

| | 0.5 seconds a picture | 1.3 seconds a picture |
|---|---|---|
| Under half a second each | The page shows some of the names, each for one picture. No line, on neither | The same, with about one name in three |
| 1 second each | Each item has two pictures. Its line comes with the second one, half a second before the next item | One picture for most items: names and no line |
| 3 seconds each | Its line after half a second | Its line after 1.3 seconds |

A check that is made for an item while the next one is under the mouse is not told in this section, since the line would stand under the wrong name. The row shows it, on the game and on the page.

### 3. How reasons travel

**Smaller since the review** (*decided*): nothing new for plugins to send. A plugin can draw on its panel and its page already, as step 1 does. Left out are `@plugin.now`, words declared by the plugins of others, and the change of the Progression Tracker.

**A reader** says which part failed, beside what it read:

```python
Unread(part="stat", code="letters_unknown", facts=(("line", 4),), place=(8, 190, 216, 11))
```

- `Reading` gets `unread: tuple[Unread, ...] = ()`, left out of comparisons. A reading can have a value and unread parts. `Reading.none("covered")` stays valid.
- `part` and `code` are words that the reader's extension declares. A fact is a whole number or a declared word, so text read from the game can never be in one.
- **This is checked in a test, or when the extension is loaded.** Nothing is raised inside a reader: that would lose the reader's whole reading.

**The way to the player:**

1. The engine takes the unread parts from the readings before the game state drops them, turns their places into the picture's pixels, and keeps them with the areas (`Looked`, `engine/loop.py:60-68`). This includes panels that were not found.
2. A plugin gets them as a new key `unread` of the state message, and as `State.unread`. **It is not a new field of `Area` or `Value`:** `Area(**a)` (`plugin.py:342`) would raise in a plugin with an older LeafPeek. A message key that is not known is ignored.
3. The host makes one line for each panel from them, and puts it in the view as `now`. An older display ignores the key and works as today.

**The host's words** are in one file: for each code a sentence, what to do, and a short form of at most 48 letters. A code without words says `This part does not read.`

### 4. What the Debugger shows besides

At the place of each unread part an outline, and beside it one line:

```
descriptions > stat, line 4 > letters_unknown   (label read, value not; 3 of 5 lines read)
player_shop > row 1 > covered
```

- It shows each picture as it is, without the waiting times of section 2.
- It is in the group `descriptions`, or the group of its reader.

### 5. Speed

**At most 1 ms a picture** beside the reading, on the desktop and in the browser. Today a picture with a description takes 36 ms (median of 49 on this Mac: status bar, shop and description; slowest 62).

- The readers hand on what they know when they give up. Nothing is searched for a second time.
- One exception: whether the hand lies on the name, or on the dot's place, is asked only after that failed. **It is searched once, and again only when a pixel there, or up to 2 pixels from there, changed by more than 24 in a channel**
  since the last search. In seven pictures that Chrome sent of one still hover the pixels were at most 5 apart; a hand that comes or goes changes some by 90 and more. So noise, and a mouse or anything else that moves elsewhere, ask for no
  new search. A mouse that moves over the name does, and so does scenery that changes strongly behind the box, which is see-through.
- Words are made only when a reason changes.
- **Measured** by `tools/measure_reasons.py`: all 293 pictures with a description, before and after in turns, the best of five runs each. The median and the 95th percentile of the differences must be at most 1 ms. In the browser the same pictures go through `tools/browser_reading`.

### 6. Privacy

- Facts are numbers and declared words. The shop's seller and title, and a character's name, cannot be in them.
- Reasons are never written to a log or a file. The view holds the item's name, as it does today.
- `tests/test_reading_privacy.py` sorts every code and fact, so whoever adds one must choose.
- `tools/count_hovers.py` prints counts and codes, and no seller, title or character's name.

### 7. What belongs to which item

| Item | What belongs there |
|---|---|
| This one | Reasons, their words, the page's section, the overlay's one line, the Debugger's lines |
| `2026-12-15-redesign-the-overlay-…` | Where that line stands and how it looks. Until then it is a row of the panel; after it, a line under the dock that is no notice, since nothing is wrong with LeafPeek |
| `2026-12-23-players-can-report-…` | Sending the codes with a report. Its spec leaves this to a later item (section "Risks"); fixed codes fit its lists of allowed words |
| `2026-12-14-progression-tracker-says-why-…` | Done for one plugin and at qa. It stays as it is |
| Later, items of their own | The two mends of section 1, under the conditions there |

## Acceptance criteria

Step 1 is 1 to 7. Shops are invented, as in `tests/test_market_checks.py`, and every reason comes from whole hovers in them, at 0.5 and at 1.3 seconds a picture.

1. Each reason gives the page's and the overlay's words of section 2, letter for letter. Case 6 gives `Name not read` and the stats.
2. For each reason there is a shop in which it would be untrue, and there it is not given. Among them: the player's own inventory over a row that was another item; stats that did not read under a covered row; stats that read and do not fit; alike rows on an unknown page.
3. The advice works. A player who does as each line says gets `Kept for this row.`, also where the whole list was covered. Not for `stats_unread` and `stats_unfit`, which give none.
4. The line comes with the second picture, and goes with the first picture of another item. With ten items hovered quickly no sentence ever stands under another item's name.
5. After the box closes, the line is there at 1.9 seconds and gone at 2.1. `Kept for this row.` comes with the picture that makes the check.
6. The section "Under the mouse" always stands above "Shop open now", and always has four lines. On the overlay no line is drawn when the row is checked, or for an item that needs no check.
7. Which checks are made, and everything that is stored, is the same as before step 1: the 495 pictures, as recorded and each one twice, give the same rows in every table of the database.
8. Every part, code and fact that a reader of LeafPeek gives is declared. A test finds one that is not, and no reading is lost for it.
9. A name on two lines no longer gives `covered`. Its code is `no_dot`: `The name of this item does not read.`
10. A plugin run with the `leafpeek` of f601c64c, and a page built from it, work with the new host. A new plugin works with that host.
11. A made-up reader of others, with a code without words, gives `This part does not read.` on the page and the overlay.
12. The Debugger names part, code and place for each unread part of the 4 names, 4 stat lines and 2 boxes above.
13. The limits of section 5 hold. All other readings of the 495 pictures are the same as before.
14. No seller, title or character name of the 495 pictures is in `unread` or `now`.

## Risks

- **The words can be right and not help:** a player who hovers item after item does not want to move the mouse off the list each time. The mend helps there, not the telling.
- **The site shows a section more** for every player with the Market Analyzer on. It stays at four lines.
- **The right end of a row where the hand is seen and the box is at the screen's right edge:** the box is then pushed left over the list, so the row may not read there either. No stored picture shows it.
- **A reason can be true and not the cause.** Where two hold, the one the player can act on is shown; the Debugger shows both.
- **The counts rest on one evening of test pictures.** The collection task will show whether ordinary shopping fails in the same places.
- **One more thing for writers of readers to declare.** It stays optional.

## The two questions, decided on 2026-12-24

1. **May a row that was read just before the hover count?** No, not in this item (section 1).
2. **On the overlay, a line only when something is missing?** Yes. The page always shows what was read.

## For the QA plan (the orchestrator posts it as a comment)

QA plan. Needed: the official site in Chrome on Windows with the game shared at 2560 × 1440, the overlay, and a player's shop with equipment. Not tested: wrong readings, which this item does not change.

1. **Hold the mouse on a piece of equipment.** The page's "Under the mouse" shows its name and stats.
2. **Stay on it.** If the page says that the shop's row cannot be read now, move the mouse off the list. It then says `Kept for this row.`
3. **Move the shop to the bottom of the screen and hover its last row.** The page says that the screen's edge may have moved the details, and the overlay that the shop is near the edge.
4. **Hover a bow or a crossbow.** They say that its stats did not read, and from step 3 on which line.
5. **Hold the mouse on the left part of the first row of a full page.** If they speak of the scroll bar, do as they say. Is it kept then?
6. **Go quickly over many items.** Does each line belong to the item whose name stands above it?
7. **Turn on the Debugger.** Does it say more, and at the right place?
