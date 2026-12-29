# Spec: a seller's name is taken from the window Character Info

Paths are in `rust/` unless they begin with `docs/` or `tests/`. The change is for the Rust version alone. The measures are in `resources/measures-windows.md`, the counts come from `resources/wrong_names.py`.

It stands alone. An accepted name goes into the visits as they are recorded today. The item about prices without a seller's name can come before or after it.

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

**Measured on the Mac:** the button SELLER INFO stands 145 columns and 63 rows from the shop's corner. It is equal to the cut from Windows in every pixel, in 9 pictures of other players' shops from 6 recordings. In the player's own shop 590 of its 1,440 pixels differ.

**Not measured:** the window on the Mac and from a browser, and what the game does with it when the shop is closed or another one is opened. The plan has a gate for each: what happens when an assumption is false.

## Design

### What counts as seen

For each pixel of the name's box, in both windows, LeafPeek knows one of three things: ink, ground, or **unknown**.

- A colour that is neither the ink's nor the ground's is **covered**, and unknown.
- **A white pixel is unknown too where its column has a covered pixel.** The weapon has 16 to 25 pure white pixels in each box, which look like ink.
- **So is white that touches unknown pixels,** also cornerwise, and white that touches that white, and so on.
- Ground stays known everywhere. The weapon is not expected to have exactly the ground's colour for that row; if it does, a right name is refused, and no wrong one is taken.

A letter is **whole** when all its columns are known and are exactly that letter.

### The two ways to a name

Tried in this order. Both windows must be in the same picture.

**1. The whole name in Character Info.** Its line reads from end to end with nothing over it, by the rules that the shop has for its own line. Drawn as the shop draws it, it agrees with every known pixel of the shop's box. At least 3 of its letters are whole in the shop. This is for a cut name (A, C), and for a name that is covered in the shop alone.

**2. A name joined from both windows.** The beginning is in sight in one and the end in the other.

- Every letter is whole in at least one window.
- At least 3 letters are whole in both, and they are the same letters at the same places.
- The places come from the width. Both boxes centre the name, so the joined name's width fixes where each letter must stand in each box. The joined name is drawn in both, and must agree with every known pixel of both.
- Only one name fits.

**Otherwise the name stays unread.**

### Three conditions for both ways

1. **The window came while this shop was in sight.** One picture shows the shop without Character Info, a later one shows both, and the shop was in every picture between. So a window left open from the shop before proves nothing.
2. **Two pictures in a row give the same name.** A picture that is sent again is not a second one.
3. **The shop has the button SELLER INFO,** seen at least once since it came in sight. And the name is not the player's own.

### How often a wrong window would pass

Another player's window is open, and its name is compared with the shop's. Counted with 192 recorded sellers' names, and with about 99,000 made ones that have the same lengths and similar letters. Both letter sets give nearly the same; the worse figure stands here.

| Letters whole | Way 1, made names | Way 1, recorded names | Way 2, made names | Way 2, recorded names |
|---|---|---|---|---|
| 1 | 1 in 1,100 | 1 in 900 | 1 in 8,800 | 1 in 6,900 |
| 2 | 1 in 17,000 | 1 in 7,000 | 1 in 95,000 | 1 in 98,000 |
| **3** | **1 in 220,000** | 1 in 15,000 | **1 in 990,000** | none in 1.5 million |
| 4 | 1 in 3 million | 1 in 34,000 | 1 in 12 million | none in 1.2 million |

For way 1 these are the letters in sight in the shop, for way 2 those whole in both windows.

**The limit is 3 letters,** the fewest with which fewer than 1 in 100,000 made names pass. Below it lies too much chance; above it, names of 4 letters could never be helped once one is covered.

**A share of the name says nothing more.** With 3 letters in sight, names of which that is half or more pass as often as the others. So the rule "half of the letters" is gone.

**Names that are alike are the real danger.** 3 of the 18,336 pairs of recorded sellers look the same under some cover that leaves 3 letters or more whole. No limit on letters helps there. Condition 1 does: the other's window must have been opened while this shop was in sight.

### Case B stays unread

It has one letter whole in both windows, of 6.

- **What that letter proves:** its place in both boxes and the two ends in sight fix the width. Where both names have 6 letters and the covers of case B, 1 in 480 wrong windows still passes (made names), and 2 to 4 in 1,056 of the recorded ones.
- **What would be wrong then:** a name that nobody has, or a third player's, made from the beginning of one and the end of the other.
- **That is not safe,** so such a shop stays without a seller, and the player is told that the click did not help.

Single pixels in sight between the weapon's could prove more. Nobody has counted them, so nothing rests on them. The plan has them counted; a lower limit would be a change of this spec.

### How the name is written

As the shop's reader would write it, with the same rule for I and l (`with_capital_i`, `reader/src/names.rs:41`). Two players whose names differ only in I and l look the same in both windows, as they do in every shop today.

### How long a name holds

Once taken, the name is put into the shop's value before anything else in the plugin sees it. So visits, colours, deals and sales work as if it had read there.

It holds without the window, as long as the shop stays in sight. **It is forgotten, and so is the proof, at once when:**

- a picture has no shop, or none came for 2 seconds;
- the title reads and is another one;
- the shop's own line reads: then that name counts, as today.

**A picture that disagrees** has a letter whole in the shop where the name has another. The name is left out in that picture, and forgotten after two in a row. This alone begins and ends no visit: the visit goes on if the name is back within 2 seconds (`GONE`, `market/src/visits.rs:42`). A swaying weapon only makes pixels unknown, so it does not disagree.

When the shop was away for a moment, its visit still goes on once the name is proved again within a minute (`JOIN`, `market/src/visits.rs:46`).

### What the player is told

One more line under "Seller's name not read, so nothing is recorded". The first line comes 2 seconds after the shop came in sight, the others when both windows were in sight for 2 seconds. So nothing is said of a name that is covered for a moment.

| What LeafPeek sees | On the game | On the page |
|---|---|---|
| Name in plain view, no window | "For the seller, click SELLER INFO" | "The seller's name cannot be read here. Click SELLER INFO in the shop: the name may be readable there." |
| Something over the name, no window | "Uncover the name, or click SELLER INFO" | "Something covers the seller's name. Move the mouse or a window off it, or click SELLER INFO in the shop." |
| The window was there before the shop | "Close Character Info, click SELLER INFO again" | "Character Info was open before this shop was in sight, so it can be another player's. Close it, then click SELLER INFO in this shop." |
| The names disagree | "Character Info shows another player" | "Character Info shows another player. Close it, then click SELLER INFO in this shop." |
| Neither way gives a name | "Character Info did not help with the name" | "Character Info did not help: too little of the name can be seen in the two windows. If the mouse or a window covers it, move that away. Otherwise this shop stays without a seller." |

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
2. **Wrong windows, way 1:** of 1,000,000 random pairs of different names, with covers that leave 3 letters or more whole, at most 10 pass.
3. **Wrong windows, way 2:** the same, with 3 letters or more whole in both.
4. **The limit:** with 3 letters whole the right name is taken, with 2 it is not, in both ways.
5. **Case B's shape,** 6 letters with one whole in both, gives no name, and the line "did not help" comes.
6. **A weapon's white pixels** in the box, touching covered ones or in their columns, never give a wrong letter. With the cover swaying by a pixel in 100 pictures, the name is known throughout, and there is one visit.
7. **A window that was open before the shop** gives no name, also when it is the right one.
8. **The next shop:** after one picture without the shop, the same title with a covered name has no seller until it is proved anew.
9. **Disagreeing:** one picture that disagrees ends no visit and begins none. After two in a row the name is gone.
10. **I and l:** a name with either is written the same from both windows as from a shop where it reads.
11. **The lines** are those of the table, each in its case alone, none in the first 2 seconds, in the own shop, or without SELLER INFO. None on the game is longer than 47 letters, and none has another player's name.
12. **Nothing moves otherwise:** in all stored pictures no seller read before is lost or changed.
13. **On the Mac and from a browser** no name is taken and no advice given until the plan's gate for it is passed.
14. **A report's picture** shows no pixel of the window, wherever it lies.
15. **The real pictures from Windows:** A and C give the seller. B gives none. No picture gives a wrong name.

## Risks

- **A wrong name can still pass:** the player opens another player's window while the shop is in sight, and the names agree in all that can be seen. By the counts that is about 1 in 220,000 for names that have nothing to do with each other, and certain for two that differ only where nothing is seen.
- **Another shop in the very next picture.** Where no picture between shows that the first shop was closed, the title is the same and no letter disagrees, the name passes to it. Pictures come several times a second, and opening another shop takes a click.
- **A new version of the game can change the window.** Then it is not found, and shops stay without a seller as today.
- **The advice may disturb** in shops whose seller the player does not care for. It is one grey line. The owner's trial decides.
- **The click helps less often than hoped.** With a weapon over 2 letters at each side, only names of 7 letters or more can be joined.
