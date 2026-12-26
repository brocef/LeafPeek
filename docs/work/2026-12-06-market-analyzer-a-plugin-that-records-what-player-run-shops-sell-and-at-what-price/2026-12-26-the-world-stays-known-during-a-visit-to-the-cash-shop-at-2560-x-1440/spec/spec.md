# Spec: the world during a visit to the Cash Shop, at 2560 x 1440

## Capability changes

> Revised on 2026-12-26 after two reviews and the owner's answer about the size. The main change: a picture sent again does not count.

- **Changed: `leafpeek.capabilities/reading/world-and-channel`.** At 2560 x 1440 the world is also kept while the Cash Shop is open.

## Problem

At 2560 x 1440 a picture can be a whole screen on which the game draws at another size, where a login would not be recognised. So `Whereabouts.see` (`leafpeek/engine/whereabouts.py:139-144`) ends the
world once pictures have shown neither the status bar nor a screen before play for more than 5 seconds (`NO_PICTURES_WORLD`). The Cash Shop is such a screen.

At 1366 x 768 there is no such limit (`fills` is True), so a visit loses nothing there, unless its pictures are sent in parts (see "Known limits"). At every other size the world is not known at all.

## Goals

1. The Cash Shop's own screen is recognised at 2560 x 1440.
2. While it is in sight in new pictures the world stays, however long the visit takes. The 5 seconds begin again with each of them.
3. No new way to a wrong world. One that exists, a share that stalls on a picture of the status bar, can also follow a visit now (Known limits).

## Non-goals

- Any other screen without a status bar.
- The channel. All its rules stay, and a visit ends it as before.
- The Cash Shop at any other size. It was never seen there, and it is not needed: see "Problem".
- `UNKNOWN_WORLD` (from a screen before play), missing pictures, and a new window: all as before.
- The overlay. It could be hidden in the Cash Shop as on the screens before play, since nothing is read there. That is for an item of its own.

## Design

### What is looked for

Four pieces of the screen, each only at its own place, in grey, by correlation, as the book is (`leafpeek/builtin/before_play.py`):

| Piece | Place (x, y, width, height) | Why |
|---|---|---|
| "Preview" | 340, 112, 130, 46 | the same in three pictures of one visit |
| "Cash Inventory" | 340, 758, 250, 52 | as above |
| "Item Inventory" | 340, 1040, 250, 50 | as above |
| the tab "CART" | 2040, 155, 165, 70 | far from the other three; may look different while it is open |

**Three of the four must reach 0.8.** So the mouse, or the open cart, can take one away.

**Not used:** the corner of the book, since the screens before play show a book as well; the row of tabs and "EXIT", which change with the mouse; and the mushroom, which is only a drawing and says nothing about the screen.

### What was measured

On 2026-12-26. "Others" are all 7,763 usable recorded pictures on this Mac, the ones of another size enlarged to 2560 x 1440. Among them are 163 of the screens before play. No recording on this Mac shows a login at 2560 x 1440 itself.

| | Preview | Cash Inventory | Item Inventory | CART |
|---|---|---|---|---|
| the shop as Chrome sends it, or on Windows | 1.000 | 1.000 | 1.000 | 1.000 |
| the shop faded to a fiftieth | 0.974 | 0.965 | 0.971 | 0.973 |
| halved and enlarged again, as from the server's page, the least | 0.960 | 0.953 | 0.949 | 0.944 |
| the same with every other pixel only, the least | 0.917 | 0.897 | 0.891 | 0.889 |

| In one other picture, the most | Pictures | Best piece | Second | Third |
|---|---|---|---|---|
| of 2560 x 1440 | 1,871 | 0.354 | 0.242 | 0.110 |
| of 1366 x 768, enlarged | 5,118 | 0.377 | 0.269 | 0.116 |
| of any other size, enlarged | 774 | 0.412 | 0.184 | 0.135 |

 The limit is 0.8 and not the book's 0.9, since 0.9 would lose the last kind of the shop's pictures.

The three rows of the shop itself come from cuts laid on noise, since no whole picture is on this Mac.

### Which sizes

2560 x 1440 only, also with a browser's title bar above it and at exactly twice the size, as for the book. A game at 1366 x 768 that is stretched over the whole picture is recognised too: the cuts made that small and enlarged again are still found. The book is then recognised as well, so a login does not go unseen. Where a game of any other size
has the pieces is not known; a shop drawn smaller within the picture is not found.

**Can the size be changed in the Cash Shop?** The owner, on 2026-12-26: "No, resolution cannot be changed in the cash shop." Full screen was asked about too and not answered, so it is not known. The rule stays the careful one: a picture of another size does not keep the world, and the usual limits run from
the last picture that showed the shop. After the shop the size can still be changed, in play and on the screens before it.

### What the engine does with it

- **When it looks:** only in a whole picture at 2560 x 1440 without a status bar and without the book, and only while a world is known. In play it costs nothing.
- **What it changes:** in play, a picture that shows the shop begins the 5 seconds anew. Nothing else.
- **The 5 seconds are asked first.** When they are over already, a picture of the shop does not bring the world back or keep it.
- **From a screen before play** the shop counts for nothing, since it can only be entered from the game.
- **A picture sent again does not count.** A browser's share that stalls repeats its last picture for as long as it likes. If that one shows the shop, the player could meanwhile log in to another world, and the old one would be kept in play. So only a new picture begins the 5 seconds anew.
- **A picture sent in parts** is not looked at.
- **Missing pictures:** more than 1.25 seconds without one still end the world once 5 seconds have passed since the *status bar* was last seen. So such a gap during a longer visit still loses it.

### Known limits

- **A share that stalls after the visit** on a picture of the status bar keeps the world while the player logs in to another one, as without a visit. Found in review: 23 of 20,000 evenings with a visit before each logout and long stalls, against 21 on main.
- **A shop that stands still.** If no new picture comes for more than 5 seconds because nothing on the screen moves, the world is lost, as today.
- **Missing pictures.** After a gap of more than 1.25 seconds, later than 5 seconds after the last status bar, the world is lost by the old rule, as today.
- **Pictures sent in parts.** While no status bar is found, whole pictures come 2 seconds apart, which is such a gap. So a visit loses the world there, also at 1366 x 768. Nothing sends parts yet.

## Acceptance criteria

1. Every set of the cuts (pictures 105, 118 and 131) laid at its places is recognised: as it is, as Chrome sends it, with 28 rows of title bar above, doubled, halved and enlarged again from each of the four starts, and at a tenth of its brightness.
2. Any one of the four pieces may be painted over. With any two painted over it is not recognised.
3. Not recognised: noise, one colour, a made-up login, channel and character screen, the shop's picture at 1366 x 768 or moved by 8 pixels, and a picture that is not in colour.
4. The recorded visit's times, through the engine at 2560 x 1440 (dark for 1.05 seconds, the shop for 6.87, dark for 1.06): the world is known all the while. Also with the shop open for 60 seconds. This is at one new picture every 0.27 seconds, as recorded; at one every 2 seconds the world is lost.
5. After the last picture of the shop, pictures that show nothing known end the world when more than 5 seconds have passed, and not before.
6. A picture of the shop sent again does not begin the 5 seconds anew. The shop seen for the first time more than 5 seconds after the status bar does not keep the world. Seen from a screen before play, it does not lengthen the 2.5 seconds.
7. The channel is unknown after a visit, as before. An evening without a Cash Shop gives the same world and channel in every picture as on 177d8cf4.
8. In recorded pictures of play and login on this Mac no piece reaches 0.5, and the shop is recognised in none.
9. Of 20,000 made-up evenings with visits, logins and changes of size (also while the shop is open), no more have a wrong world than on 177d8cf4 with the same evenings, and none in play. The world is lost less often. They are run without and with a browser's share that stalls: for up to a minute, often beginning in the shop, and with logins straight from it.
   With stalls the older rule gives wrong worlds in play too, so there no more than its. The evenings must be able to find the fault: a rule that takes a picture sent again for the shop gives more.
10. Looking takes under 1 millisecond, and it is not done in a picture with a status bar, nor while no world is known.

11. **On the Windows computer,** `tools/measure_cash_shop.py` over the whole recorded visit: each picture that shows the shop is recognised, also the fading ones, with each piece's lowest score noted; the world stays known. Over the stored pictures of play and of the screens before play at 2560 x 1440 the shop is found in none. Its output also says whether a login at that size is among them.

## Risks

- **The shop may look different** with a sale, a window over it or after an update. Then it is not recognised, and the world is lost as today.
- **A false find would keep an old world.** It needs three pieces at their exact places; the third best of any other picture reached 0.135.
- **Leaving the shop for a login unseen.** If the game lost its connection there and drew its login at another size, the player would have 5 seconds to be in another world. Logging out and entering again took 8.5 seconds at the quickest.
- **Not verified:** a whole real picture on this Mac, a real browser's picture, and any visit but one.
