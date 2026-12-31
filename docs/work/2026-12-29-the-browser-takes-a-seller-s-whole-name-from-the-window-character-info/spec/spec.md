# Spec: a seller's whole name from the window Character Info, from a browser too

Paths are in `rust/` unless they begin with `docs/`, `tasks/` or `web/`. Lines are those of commit cb5c018c2. The numbers are in `resources/measures.md`.

## Capability changes

- **Changed:** `reading/player-shops` (the seller's name by the window Character Info) and `plugins/market-analyzer` (the shop gets its seller, and the player is told what to click): both from a browser's pictures too, with the interface at double size.

## Problem

The shop cuts a long name off at both ends. In local development LeafPeek then says "For the seller, click SELLER INFO", and takes the name from the window that opens. In a browser it does neither: one function says no for every browser (`reader/src/character_info.rs:44`).

**No real picture of that window from a browser exists.** 545 were looked through. What could be measured are two captures from a Mac, changed as Chrome would change them.

## Goals

1. From a browser, with the interface at double size, the name is taken from the window as in local development, by the same proof.
2. No name that is not the seller's. Where the pictures leave a doubt, there is no name.
3. The player is told to click SELLER INFO only where that can help.
4. Nothing changes in LeafPeek's own captures.

## Non-goals

- **The interface at normal size from a browser.** Shops are not read there.
- **Another rule of proof.** Three whole letters, two pictures in a row, and a window that came while this shop was in sight: all stay.
- **White of a cover in the line's first or last row.** That is `2026-12-29-a-seller-s-name-white-of-a-cover-at-the-first-or-last-row-of-the-line-does-not-count-as-ink`. It is the same in every kind of picture.
- **The pictures of a report.** The window is blacked out there already (`near_windows`).

## Design

### Finding the window

The same parts as in the game's own pictures, compared near:

- **The title** by the near search, within 100 in the mean squared difference.
- **The corners and the left edge** by the two pixels of the frame, its dark line and its white rim, each within 30 in a channel. Only there the piece is compared, by the rule that `near_windows` has: 30 in each channel, and one pixel of 16 may be further off, beside two.
- **The right edge and the lower right corner alone say nothing.** In near colours other windows look the same. Together with another corner the lower right one counts.

Where the window is follows from these as today. Where a part is seen and the window's place is not certain, the answer is "in_part".

**Rejected:** using `near_windows` itself. It compares at every place, 40 to 120 ms a picture.

### The name

- **White** is a brightness of 249 or more. Brightness comes for every pixel.
- **Ground** is within 4 of the row's grey in brightness, and within 40 in each channel. The channels keep a coloured cover from counting as ground.
- **Everything after that is the same code:** letters, whole letters, and the comparison with the shop's line, which a browser's picture gives already.

### SELLER INFO

It is compared as a browser's picture, not exactly (`reader/src/player_shop.rs:311` says "not a browser" today). It is seen in 332 of 334 real pictures so.

A column off the blocks of colour it is mostly not seen. Then there is no advice and no name, which is safe. No real picture was ever off, so nothing is built for it.

### Switched on for each system by itself

The code comes first and stays switched off. It is switched on for Windows, and for a Mac, once **one real picture from Chrome on that system** was read right. The picture needs a shop and the window its button opened; any seller will do.

- **Why not at once:** a wrong name gives one player's prices to another, and that cannot be taken back. And advice to click a button is wrong if the window is then not read. The made pictures say that both are unlikely. One picture settles it.
- **The system** is told by the letters that are used (`Context.letters`), as elsewhere.
- **Rejected:** taking the pictures of one system for both. The two send colours differently.

## Acceptance criteria

"Made" are drawn windows sent as Chrome on Windows and on a Mac, at the four starts: eight ways. Unless another is named, the test is `reader/tests/character_info.rs`, and it reads past the switch.

1. **A cut name is given** in all eight ways and both letter sets, for 50 made names each, when it is whole in the window.
2. **Never another's.** For 2,000 made pairs of a seller and another player, each covered at a random place, no name is given that is not the seller's.
3. **A cover costs no more than today.** Of the made names covered in the shop, at least 9 of 10 that LeafPeek's own capture gives are given lined up.
4. **Its parts:** with one part of the window covered at a time, the window is found or the answer is "in_part". It is "not open" only where no more than the right edge and the lower right corner are in sight.
5. **Not where it is not:** in the 545 stored pictures from browsers it is found in none. Asked for, since it needs the owner's pictures.
6. **SELLER INFO** is seen in all made pictures of another's shop that are lined up, never in the own shop, and in at least 332 of the 334 real ones. The last is asked for.
7. **The switch:** while it is off for a system, a browser's picture from there gives `seller_info` false and no window. While it is on, both. For each system and both states.
8. **The advice and the record:** with it on, the scenes of `market/tests/character_info.rs` that run for the game's own pictures give the same lines and the same visits from a browser.
9. **LeafPeek's own captures** answer as before: the tests there stay as they are, and the answer books agree.
10. **Time:** a picture with a shop and no such window takes at most 2 ms more, in half of the 334 real pictures, in the released program on the owner's Mac. Measured, not a test that can fail by chance.
11. **A real picture:** before the switch is set for a system, its picture gives the name that stands in the window, or "not enough" where too few letters are whole in the shop. This is written into `resources/measures.md`, without the name.

## Risks

- **The limits for the name come from two captures.** Real pictures may have white under 249 beside dark pixels. The likely result is no name; criterion 11 shows it.
- **A seller's weapon over the name** was seen in LeafPeek's own capture and never from a browser. Its white is left out by the same rule as today. A mistake here is the one that could give a wrong letter, so the pairs of criterion 2 have covers with white in them.
- **Until the pictures are there, players have nothing of this.**
- **The Market Analyzer moves to TypeScript** (`2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit`). Nearly all of this item is in the reader, which stays Rust.
