# Spec: a seller's name is taken from the window Character Info

Paths are in `rust/` unless they begin with `docs/`. The change is for the Rust version alone. A **shop without a name** is another player's shop whose seller did not read. What its prices are good for is the item `2026-12-28-market-analyzer-a-shop-whose-seller-cannot-be-read-still-gives-its-prices-to-the-market-values`; neither item waits for the other.

## Capability changes

- **Changed:** `reading/player-shops` (the seller's name can come from the window Character Info) and `plugins/market-analyzer` (it says what to do, and records the shop with its seller).
- **New term:** `character-info-window`.

## Problem

The game centres a seller's name in a box 85 pixels wide and cuts off what does not fit. `centred` (`reader/src/player_shop.rs:541`) refuses a name that is cut, or that has anything over it, which is right. But then the shop has no seller, and the player is told only "Seller's name not read, so nothing is recorded" (`market/src/analyzer/shop.rs:35`).

The shop's button SELLER INFO opens the window "Character Info", where the whole name stands. LeafPeek does not know that window: nothing in the code, the documents or the stored pictures on the Mac has it.

## Goals

1. Where a seller's name does not read, the player is told what to do.
2. After one click on SELLER INFO the shop is recorded with its seller.
3. A name is taken only when it agrees with what the shop shows of it. Else none is taken.

## Non-goals

- **Working out a name from its visible part,** or recording a shop under a mark made from it. The owner chose the window.
- **Remembering for the next visit** that a cut name belongs to a seller. Each time the shop is opened, the click is needed again.
- **Anything else in Character Info,** such as the level, the job or the guild. It is not read.
- **Clicking for the player.** LeafPeek never sends input to the game.

## What nobody has seen yet

The only pictures of the window are 6 on the Windows computer. These are **assumptions**, and the plan has them checked before any code:

1. The window has a title that is the same for every player, by which it is found.
2. The name stands on one line, in the letters that names have in shops (`FONT`, `reader/src/names.rs:12`), in one colour on a background that is known.
3. The shop stays open while the window is.
4. SELLER INFO stands in every other player's shop.

If one of the first three is wrong, the spec is opened again. The third counts too since the other item was revised: nothing is given to a seller for a shop that is out of sight.

## Design

### What the readers give

**The shop** (`player_shop`) says two more things where its seller does not read:

- **Why:** the name is in plain view and does not fit or read, or something covers it.
- **What is in sight of it:** for each pixel of the box, whether it is the name, the box's blue, or covered. By this the name is compared.

**The window** (`character_info`, a new panel) gives the name as its letters read, every capital I as an l, and how the shop would draw it: centred, and cut at the box. It is looked for only while a plugin that needs it is on.

### When a name is the seller's

All must hold:

1. **It read alike in two pictures in a row.**
2. **It agrees with the shop at every pixel in sight:** ink where the shop has ink, and blue where it has blue. Drawn at the same place, in the same letters. One pixel that differs refuses it.
3. **Enough is in sight:** at least 4 of its letters, and half of them, stand wholly where nothing covers the box. A name that is only cut always has: of 12 capital W, the widest letter, 6 are whole in the box, and of any other letter 8 or more.
4. **The shop is in sight,** and was without a break since that part of its name was seen, under one title.

The order of the two windows does not matter, and neither does which one lies over the other: what the shop showed of the name is kept while the shop stays in sight.

**How often chance agrees.** Of 192 recorded sellers' names, laid over each other in the box, 5 of 36,672 pairs agree in 4 letters or more, and only if a cover hides exactly the places where they differ. The wrong player's window would have to be open as well.

**How it is written.** As the shop's reader would write it, with the same rule for I and l (`with_capital_i`, `reader/src/names.rs:41`). So a seller whose name reads on one day and is covered on another is one seller.

### What happens then

From then on the shop is as if its seller had read: a visit begins, with colours, deals, hovers and sales. That lasts while the shop stays in sight, the title is the same and what is in sight of the name agrees with it.

**What was seen before the name** does not go to the seller. The page in sight is read again at once; an earlier page is recorded with the seller when the player turns back to it. If the other item is built, its prices are kept without a name until then, and count once.

If the name is the player's own, it is the player's own shop, as when the name reads there.

### What the player is told

One more line under the one that says how the shop is kept. It comes 2 seconds after the shop opened, when the name has not read, so never for a name that is covered for a moment.

| What LeafPeek sees | On the game | On the page |
|---|---|---|
| The name in plain view, not read | "For the seller, click SELLER INFO" | "The seller's name does not fit its box. Click SELLER INFO in the shop, and LeafPeek reads the name there." |
| Something over the name | "Uncover the name, or click SELLER INFO" | "Something covers the seller's name. Move it away, or click SELLER INFO in the shop." |
| Character Info open, and its name does not agree | "Character Info shows another player" | "The open window Character Info is of another player. Click SELLER INFO in this shop." |
| Character Info open, and its name does not read | "The name in Character Info is not read" | "The name in Character Info is not read. Move the mouse and other windows off it." |
| Character Info open, too little of the name in sight | "Too little of the seller's name in sight" | "Too little of the seller's name is in sight to compare. Uncover it in the shop." |

- **Both ways are named for a covered name,** since LeafPeek cannot tell a window, which can be moved, from the seller's own character, which stands there in about 1 of 16 shops.
- **The line goes** once the name is known, or the shop is closed.
- **Never in the player's own shop,** which has no such button: only where "BUY ITEM" was seen.
- **Only where the window can be read.** Until its reading from a browser's pictures is measured, no advice is given there.
- **The other player's name is never shown** in these lines.

### A browser's pictures

The colours are near the game's, never exact. The shop's box is already put into its own colours first (`seller`, `reader/src/player_shop.rs:515`), and the comparison uses that copy. A pixel that fits no colour counts as covered. So more is unknown there, and nothing wrong passes that would not pass otherwise. The window needs the same for its name's line.

### Privacy

- **Kept:** the seller's name with the shop, as for every shop today. Nothing new in kind, but shops that had no name before now have one.
- **Not kept:** the name of any other player whose Character Info is open, and what is in sight of a seller's name. Both are only in memory, and in no log.
- **In a picture for a problem report** the window is covered, also where it lies over a shop's rows, which are shown there (`SHOWN`, `reader/src/showable.rs:32`).

`docs/privacy.md` lists what is read, and gets the window. The official site's Privacy Policy stays true in what it says of sellers' names. If it is to list the windows that are read, this is one more, for the owner's specialist.

## Acceptance criteria

With made-up names and shops, in both letter sets.

1. **A cut name:** names of 12 wide letters, advance 88 and more, are not read in the shop, and are known once their window is open for two pictures. The record has the seller, once.
2. **Another player's window:** none of 10,000 random pairs of names is taken, whole, cut, or with a random cover over the shop's box.
3. **One letter more or less, or another letter,** also at the ends that are out of sight: refused where the drawing differs in one pixel in sight. Where it does not, the case is counted and written down.
4. **A covered name** with 4 letters and half of them in sight is known. With fewer it is not, and the line for that is said.
5. **Every order:** window before shop, shop before window, the window over the shop's name. Each gives the seller. After one picture without the shop, the name has to agree anew.
6. **The next shop:** with the first seller's window still open, another shop with the same title gets no name from it.
7. **I and l:** a name with either is written the same from both windows.
8. **The lines** are those of the table, each in its case alone. None is longer than 47 letters, and none has a name of a player that is not the shop's.
9. **Nothing moves otherwise:** in all stored pictures no seller read before is lost or changed, and no window Character Info is found.
10. **From a browser:** simulated pictures of both systems at the four starts give the name or none, never another.
11. **A report's picture** shows no pixel of the window, wherever it lies.
12. **The real window:** each of the 6 pictures from Windows gives the seller, or a reason that is written down.

## Risks

- **Two sellers whose names differ only out of sight** look the same. Then the open window decides, and it is the one that the shop's button opened, unless the player opened the other one's.
- **A new version of the game can change the window.** Then no name is taken, and the shop is recorded without one.
- **The advice may be tiresome** in shops whose seller the player does not care for. It is one grey line, and goes with the shop. The owner's trial decides.
