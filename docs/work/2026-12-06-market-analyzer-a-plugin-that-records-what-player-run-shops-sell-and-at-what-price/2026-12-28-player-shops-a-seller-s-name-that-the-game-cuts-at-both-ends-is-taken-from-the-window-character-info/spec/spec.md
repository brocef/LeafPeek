# Spec: a seller's name is taken from the window Character Info

Paths are in `rust/` unless they begin with `docs/` or `tests/`. The change is for the Rust version alone. The measures are in `resources/measures-windows.md`, the counts from `resources/wrong_names.py` and `resources/coin_hidden.py`.

An accepted name goes into the visits as they are recorded today. The item about prices without a seller's name is built first, since both change the same files. By content neither needs the other.

## Capability changes

- **Changed:** `reading/player-shops` (the seller's name can come from the window Character Info) and `plugins/market-analyzer` (it says what to do, and records the shop with its seller).
- **New term:** `character-info-window`.

## Problem

The game centres a seller's name in a box 85 columns wide and cuts off what does not fit. The seller's own weapon can hang over it. `centred` (`reader/src/player_shop.rs:541`) refuses both, which is right. But then the shop has no seller and nothing of it is recorded, and the player is told only "Seller's name not read, so nothing is recorded" (`market/src/analyzer/shop.rs:35`).

The shop's button SELLER INFO opens the window "Character Info", with the name in a wider box. LeafPeek does not know that window.

## Goals

1. Where a seller's name does not read, the player is told what to do.
2. After a click on SELLER INFO, a shop whose name can be proved is recorded with its seller.
3. A name that is not proved is never taken. A wrong name is worse than none: it gives one player's prices and sales to another.
4. Where the click does not help, the player is told that too.

## Non-goals

- **Guessing a name** from its visible part, or by likelihood.
- **Joining a name** from the letters in sight in the two windows. See "Case B stays unread".
- **Remembering for the next visit** which name a shop had. Each time, the click is needed again.
- **Rows seen before the name was known.** They are not recorded, as today. A page that was looked at before the click counts once it is in sight again.
- **Prices without a name.** That is the other item.
- **Anything else in Character Info.** It is not read.
- **Clicking for the player.** LeafPeek never sends input to the game.

## What is measured, and what is not

**Measured on Windows,** for three sellers: A (name cut in the shop), B (weapon over the name), C (an older recording).

- Both windows stand side by side, and neither covers the other.
- The name's box is 106 columns wide, from column 12, and the name is centred in it.
- The ink is pure white. The ground is grey, equal in all three channels.
- Drawn as the shop draws it, the name from the window is equal to the shop's box in every pixel, for A and C.

**Measured on the Mac:**

- The button SELLER INFO stands 142 columns and 60 rows from the corner that the shop's reader counts from. It is equal to the cut from Windows in every pixel, in 489 pictures of other players' shops. In the player's own shop 590 of its 1,440 pixels differ.
- The title of Character Info, its four corners and its left and right edges are in none of 600 pictures without that window. **Its top edge is in 97 of them and its bottom edge in 21,** since other windows draw the same.

**Not measured:** the window on the Mac and from a browser, and what the game does with it when the shop is closed or another one is opened. The plan has a gate for each: what happens when an assumption is false.

## Design

### What counts as seen

For each pixel of the name's box, in both windows, LeafPeek knows one of three things: ink, ground, or **unknown**.

- A colour that is neither the ink's nor the ground's is **covered**, and unknown.
- **A white pixel is unknown too where its column has a covered pixel.** The weapon has 16 to 25 pure white pixels in each box, which look like ink.
- **So is white that touches unknown pixels,** also cornerwise, and white that touches that white, and so on.
- Ground stays known everywhere. The weapon is not expected to have exactly the ground's colour for that row; if it does, a right name is refused, and no wrong one is taken.

A letter is **whole** when all its columns are known and are exactly that letter. **A letter seen in part never counts as whole,** also where what is seen of it fits. Its known ground is still compared.

### The way to a name

Both windows must be in the same picture.

- **The name is whole in Character Info.** Its line reads from end to end with nothing over it, by the rules that the shop has for its own line.
- **It agrees with the shop.** Drawn as the shop draws it, it agrees with every known pixel of the shop's box.
- **At least 3 of its letters are whole in the shop.**

This is for a cut name (A, C), and for a name that is covered in the shop alone.

**Otherwise the name stays unread.**

### Three more conditions

1. **The window came while this shop was in sight.** One picture shows the shop without Character Info, a later one shows both, and the shop was in every picture between. So a window left open from the shop before proves nothing.
2. **Two pictures in a row give the same name.** A picture that is sent again is not a second one.
3. **The shop has the button SELLER INFO,** seen at least once since it came in sight. And the name is not the player's own.

### When Character Info counts as closed

"Without Character Info" means closed, and not "not recognised". The window **was there** when a picture shows any of these:

- its title, one of its corners, or its left or right edge;
- two such windows, or parts of two.

A picture with the window there, in whatever state, never serves as the one without it. The top and the bottom edge alone say nothing, since other windows have the same.

A window that is wholly hidden behind another cannot be noticed. That is named under "Risks".

### How often a wrong window would pass

Another player's window is open, and its name is compared with the shop's. Counted with 192 recorded sellers' names, and with about 99,000 made ones that have the same lengths and similar letters. The worst figure stands here, of both letter sets, and of names covered at one end and at both.

| Letters whole in the shop | Made names | Recorded names |
|---|---|---|
| 1 | 1 in 870 | 1 in 690 |
| 2 | 1 in 12,000 | 1 in 6,600 |
| **3** | **1 in 169,000** | 1 in 14,000 |
| 4 | 1 in 2.5 million | 1 in 32,000 |

**The first count was too good** (1 in 220,000 for 3 letters). It compared the ink of letters seen in part, which can be the cover's own. Only their ground is compared now. The figures are of a model: criterion 2 counts the same with the finished reader.

**The known ground matters.** Without the ground in letters seen in part, 1 in 37,000 would pass with 3 letters.

**The limit is 3 letters,** the fewest with which fewer than 1 in 100,000 made names pass. Below it lies too much chance; above it, names of 4 letters could never be helped once one is covered.

**Names that are alike are the real danger.** 3 of the 18,336 pairs of recorded sellers look the same under some cover that leaves 3 letters or more whole. No limit on letters helps there. Condition 1 does: the other's window must have been opened while this shop was in sight.

### Case B stays unread

There the weapon covers the end of the name in the shop, and its beginning in Character Info. The name is whole in neither, so the shop stays without a seller, and the player is told that the click did not help.

**Joining the two parts was considered and struck.** The only case ever seen has one letter whole in both windows, of 6, and one letter proves too little: 1 in 480 wrong windows would pass (counted by the script as it was in commit 59ac7d781). The result would be a name that nobody has, or a third player's.

**To be taken up again,** as an item of its own, when one of these is there:

- a recording of a shop with 3 letters or more whole in both windows;
- the count of single pixels in sight (the plan has them counted) shows that in case B fewer than 1 in 100,000 wrong windows would pass.

### How the name is written

As the shop's reader would write it, with the same rule for I and l (`with_capital_i`, `reader/src/names.rs:41`). Two players whose names differ only in I and l look the same in both windows, as they do in every shop today.

### How long a name holds

Once taken, the name is put into the shop's value before anything else in the plugin sees it. So visits, colours, deals and sales work as if it had read there.

It holds without the window, as long as the shop stays in sight. **It is forgotten, and so is the proof, at once when:**

- a picture has no shop in sight, or none came for 2.5 seconds;
- the title reads and is another one;
- the shop's own line reads: then that name counts, as today;
- a letter disagrees for the second time (below).

2.5 seconds, since a player can choose 1 picture a second. They then come a little more than a second apart, and one may be missing.

**When the shop was away for a moment,** its visit still goes on once the name is proved again within a minute (`JOIN`, `market/src/visits.rs:46`).

### When no shop is in sight

LeafPeek finds a shop by its coin alone (`locate`, `reader/src/player_shop.rs:144`), and an item's description can hide the coin. So a picture without the coin is not yet one without the shop.

**No shop is in sight when the coin is not found, and no second mark stands at its old place either:** SELLER INFO, or an arrow of the scroll bar. While one stands there, the name is kept. Nothing of the shop is read in such a picture, as today, and it counts neither as a picture with both windows nor as the one without Character Info.

**How often:** in the Mac's recordings the coin is hidden in 9 pictures of a shop, beside 2,311 that show it. In 2 of the 9, one after the other, an arrow still stood there. In the other 7 the game's Options covered all marks, or the picture was taken while the game changed its size. There the name is forgotten and has to be proved again. All 9 are of the player's own shop, so how often it happens in others' shops is not known.

### A letter that disagrees

A picture **disagrees** when a letter that is whole in the shop is another one than the name has at that place. A swaying weapon only makes pixels unknown, so it does not disagree.

1. **After one such letter the name is in doubt.** It is left out from that picture on.
2. **It comes back** with the first picture that shows the letter at that place whole and agreeing. A picture in which that place is covered changes nothing.
3. **A second disagreement forgets it,** also a later one, after the name had come back. Then the window has to be opened anew.

**No row is ever stored under a name in doubt:**

- **Rows read while it is in doubt** go to no seller, also when the name comes back. They count once they are in sight again. If the item about prices without a name is built, they are kept there, without a name.
- **Rows from before** stay with the seller. In each of those pictures nothing disagreed.
- **The visit** gets no rows meanwhile. It goes on if the name is back within 2 seconds (`GONE`, `market/src/visits.rs:42`), and ends otherwise, as with a name that is covered.

**The refusal holds everywhere.** Today, where no seller reads, `Analyzer::seller` (`market/src/analyzer/shop.rs:574`) gives the open visit's seller to a shop that has a row in common with it. So a second shop with the same title and one equal row would still get the first one's name. A name that disagrees may come from nowhere: not from the open visit either, whether that name came from Character Info or was read in the shop itself. The three rules above hold for both.

### What the player is told

One more line under the one that says that the seller's name is not read.

**When it comes:** once the name was unread for 2 seconds without a break, and in at least two pictures. The time runs from the first picture without the name, and not from when the shop came in sight. It begins anew each time the name is known or no shop is in sight. The last two lines of the table need both windows in sight for those 2 seconds too. So nothing is said of a name that is covered for a moment, however long the shop was open before.

| What LeafPeek sees | On the game | On the page |
|---|---|---|
| Name in plain view, no window | "For the seller, click SELLER INFO" | "The seller's name cannot be read here. Click SELLER INFO in the shop: the name may be readable there." |
| Something over the name, no window | "Uncover the name, or click SELLER INFO" | "Something covers the seller's name. Move the mouse or a window off it, or click SELLER INFO in the shop." |
| The window was there before the shop | "Close Character Info, click SELLER INFO again" | "Character Info was open before this shop was in sight, so it can be another player's. Close it, then click SELLER INFO in this shop." |
| The names disagree | "Character Info shows another player" | "Character Info shows another player. Close it, then click SELLER INFO in this shop." |
| No name can be proved | "Character Info did not help with the name" | "Character Info did not help: too little of the name can be seen in the two windows. If the mouse or a window covers it, move that away. Otherwise this shop stays without a seller." |

- **No line promises** that the name will read, or what the game does with its windows.
- **Only where SELLER INFO was seen** in this shop. So never in the player's own shop, and not in a shop where the button is missing for a reason that nobody knows yet, such as one with nothing left.
- **Only where the window is known to read.** That is Windows at first. On the Mac and from a browser only today's line stands there, until they are measured.
- **The other player's name is never shown.**

### Where the comparison is made

In the reader, which has both windows in one picture. It gives the name only when it is proved, and otherwise one word: another player's, or not enough. So the name of another player, whose window happens to be open, never leaves the reader.

### Privacy

- **Kept:** the seller's name with the shop, as for every shop today.
- **Not kept, and in no log:** another player's name from Character Info, and the letters of a seller's name that does not read as a whole.
- **In a picture for a problem report** the window is hidden, also where it lies over a shop's rows, which are shown there (`SHOWN`, `reader/src/showable.rs:32`).

`docs/privacy.md` lists what is read, and gets the window. If the official site's Privacy Policy is to list the windows that are read, this is one more, for the owner's specialist.

## Acceptance criteria

With made-up names and shops, in both letter sets, unless a criterion says otherwise.

1. **A cut name** of 12 letters with an advance of 88 to 104 is not read in the shop. It is known after two pictures with its window, and its visit is recorded once, with the seller.
2. **Wrong windows:** 1,000,000 random pairs of different names, drawn with the fixed seed 20261228 and compared by the finished reader. Lengths and letters are mixed as in `resources/wrong_names.py`. Each cover leaves exactly 3 letters whole; half of them cover one end, half both. The model says 5 to 6 pass; at most 20 may.
3. **The limit:** with 3 letters whole the right name is taken, with 2 it is not. With 2 whole and a third seen in part it is not either.
4. **Case B's shape,** 6 letters with the beginning covered in the one window and the end in the other, gives no name, and the line "did not help" comes.
5. **A weapon's white pixels** in the box, touching covered ones or in their columns, never give a wrong letter. With the cover swaying by a pixel in 100 pictures, the name is known throughout, and there is one visit.
6. **A window that was open before the shop** gives no name, also when it is the right one. The same where at first only its title, one corner, or its left or right edge was in sight, or where two such windows were open, and it is seen whole later.
7. **The next shop:** after one picture without the shop, the same title with a covered name has no seller until it is proved anew.
8. **A hidden coin:** with SELLER INFO or an arrow in its old place, the name is still there when the coin is back. With none of them it is gone. With an arrow at another place it is gone too.
9. **One letter that disagrees:** the name is out in that picture and in all that follow with the letter covered, and back with the first that shows it whole and agreeing. A second disagreement forgets it, before or after it came back.
10. **Nothing under a name in doubt:** rows that only pictures in doubt showed are in no visit, also when the name comes back.
11. **The refusal everywhere:** shop A has its name, from Character Info or from its own line. Shop B follows without a picture between, with the same title, a row in common, and one whole letter that A's name has not. Nowhere is A's name given to B, also not in later pictures in which that letter is covered: not on the game, not on the page, not in the records, and not for the world whose prices are shown.
12. **I and l:** a name with either is written the same from both windows as from a shop where it reads.
13. **The lines** are those of the table, each in its case alone, none in the own shop or without SELLER INFO. None on the game is longer than 47 letters, and none has another player's name.
14. **Their delay:** a shop is in sight for 10 seconds, then its name is covered for 1.9: no line. For 2.1 seconds: a line.
15. **At 1 picture a second,** 1.05 seconds apart and with one missing, criteria 1, 9 and 14 hold too, 14 with 3 pictures in place of 2.1 seconds.
16. **Nothing moves otherwise:** in all stored pictures no seller read before is lost or changed.
17. **On the Mac and from a browser** no name is taken and no advice given until the plan's gate for it is passed. (The Mac's was passed on 30 December 2026: `resources/measures-mac.md`.)
18. **A report's picture** shows no pixel of the window, wherever it lies.
19. **The real pictures from Windows:** A and C give the seller. B gives none. No picture gives a wrong name.

## Risks

- **A wrong name can still pass:** the player opens another player's window while the shop is in sight, and the names agree in all that can be seen. By the counts that is about 1 in 169,000 for names that have nothing to do with each other, and certain for two that differ only where nothing is seen.
- **A window that was wholly hidden.** Another player's Character Info lies behind another window when the shop comes in sight, and appears later. It then counts as opened in this shop. The names must still agree in 3 letters.
- **Another shop in the very next picture.** Where no picture between shows that the first shop was closed, the title is the same and no letter disagrees, the name passes to it. Usually pictures come several times a second, and opening another shop takes a click. At 1 picture a second it is likelier.
- **A new version of the game can change the window.** Then it is not found, and shops stay without a seller as today.
- **The advice may disturb** in shops whose seller the player does not care for. It is one grey line. The owner's trial decides.
- **The click helps less often than hoped.** Where a weapon hangs over the name in Character Info too, it never helps.
