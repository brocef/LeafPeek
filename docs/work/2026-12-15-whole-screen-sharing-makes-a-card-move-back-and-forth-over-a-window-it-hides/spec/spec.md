# Spec: a card that moves back and forth when the picture holds LeafPeek's own overlay

Measured on 2026-12-19 on the code of commit `f45c3b7b`. No code is written yet; the choice of way out waits for an answer ("Decisions needed").

## Capability changes

- `apps/overlay`, changed: when a browser shares the whole screen, or does not say what it shares, the overlay draws a short dock and a
  warning, and no cards.

Nothing is new or removed, and no taxonomy term changes. The view's `share` field and its taxonomy term belong to part A of the
plugin-architecture item (`2026-12-15-the-game-s`).

## Problem

### It still happens, in two ways

Both were reproduced without the game. A made-up picture holds one window, found by its real small picture. The real engine reads it, the
real `Screen` lays out one card, and the Windows canvas's painter draws the result into the next picture. The clock is a number the script
moves.

**1. A windowed game in a picture of the whole screen: the card changes place.** This is the cycle the request describes.

- `Overlay.step` takes the picture's size as the game's and draws over the game's window alone (`leafpeek/overlay.py:326-327`). With a
  windowed game, the whole screen's layout is drawn shrunk inside the window, so a card is not where the layout thinks it is.
- The card moves off the window's area, and as drawn it then covers the part the window is found by.
- Measured with a picture of 1280 x 720, the game at (97, 198), 832 x 468, and a shop at (167, 221), a picture each 0.5 s: the card goes
  from x 196 to x 640 at 5.0 s, back at 8.5 s, away at 9.5 s, back at 13.0 s. That is **a cycle of 4.5 s**, without end.
- Of 300 made-up places (a few skipped, where the window did not fit), 7 went back and forth and 12 left the window never found.

**2. A full-screen game: the card changes size, not place.** The request does not name this one.

- Some plugins' cards gain lines while a window is read: the Market Analyzer adds the seller's row
  (`leafpeek/plugins/market_analyzer/main.py:251`), and the Debugger lists what it reads.
- A card grows at once and shrinks only after 3 s (`Held`, `leafpeek/host/overlay_layout.py:325-349`). An area moves cards only after 0.5 s
  (`SETTLE`, line 26), and one lost sooner is forgotten at once (line 301).
- So the card grows over the title, the window is lost before its area counts, the card shrinks 3 s later, and the window is found again.
- Measured with an inventory at (20, 230) and a card of 2 lines that becomes 8, a picture each 0.2 s: **a cycle of 3.4 s**, without end.
- A card that exists only while its window is read does the same: 10 of 250 made-up layouts went on without end, with a picture each 0.2
  to 0.7 s. No built-in plugin was checked for such a card.
- At the share page's own pace the growing card's cycle ends by itself. The page starts a picture at most every 0.5 s (`leafpeek/tools/browser_share.html:20`).
  With gaps of 0.5 to 0.7 s, all 160 simulated runs ended after the window was lost at most once. A program that sends pictures faster can
  meet it.

With the overlay not in the picture, neither case happened.

### What the request has differently

With a full-screen game and a card whose size does not change, there is no cycle. The card moves off once and stays off, since its new
place is clear of the whole window, title included. 1,000 made-up layouts (450 ordinary, 550 crowded, 500 of them with the pictures' pace
and delay varied) gave none.

### A more common fault: a window that is never found

When a window opens **under** a card, its title is hidden from the first picture. It is never found, so nothing moves the card.

- Found in 30 of 200 and 25 of 250 ordinary made-up layouts, and in about half of the crowded ones (129 of 300, 125 of 250).
- The dock does it too: with a minimap whose "WORLD" button lies under the dock's usual place, opened at 2 s, the minimap was never found.
- Nothing tells the player: the plugins behave as if the window were closed.

These shares describe made-up places, not how often a player meets it.

### When the overlay is in the picture

| Where the pictures come from | Overlay in the picture | How the code knows |
|---|---|---|
| LeafPeek's own capture, Mac | No: it takes the one window alone (`platform/mac/capture.py:133`) | By how it is made; no field says it |
| LeafPeek's own capture, Windows | No: it captures the window's handle (`platform/win/wgc.py:203`) | The same |
| Browser, a window | Expected no. **Assumption**, not measured with an overlay running | It does not |
| Browser, a tab | No: a tab's picture holds neither the game's window nor the overlay | It does not |
| Browser, the whole screen | Yes. Nothing in `leafpeek/platform/` keeps the overlay out of other programs' pictures | It does not |

The share page asks for a window but never sends what it got (`browser_share.html:226`). Part A adds that as the view's `share`.

### Who can meet it today

No command of this repository joins the two halves:

- `leafpeek run --overlay` draws from its own capture (`leafpeek/tools/run.py:116-119`).
- `leafpeek browser-app` reads a browser's pictures and draws no overlay.
- `leafpeek overlay` draws the view of a host elsewhere (`leafpeek/tools/overlay.py:35`). Only a program of somebody's own that joins it to
  a host fed by a browser can meet the fault. Part C of the plugin-architecture item, the overlay of a LeafPeek server, will.

There is one related case without a cycle: `run --overlay` beside `browser-app` with the whole screen shared. `browser-app` then reads
under the other program's cards, and finds less.

### What else LeafPeek's drawing hides

- **Every window found by a small picture** can be lost whole: the inventory, both shops, item descriptions and the minimap.
- **A faded card hides as much as a solid one.** With a card at 40% over it, the inventory's title was not found, with the browser's
  tolerant search or without.
- **A description moves nothing**: it only fades what it meets, so a card over it goes on hiding it.
- **The status bar and the gain messages** are kept clear by a fixed band and by an area tied to the status bar, so only something the
  player drags there hides them.
- **Plugins' shapes** (the Debugger's outlines, the Market Analyzer's labels) lie on what is read by design. Not measured here: part A
  hides them for these shares.

**LeafPeek's drawing was never taken for a part of the game.** Every built-in reader was given a picture with only the dock, a notice, the
Debugger's card and shapes and a 12-line card: at text sizes 1 and 1.5, as a browser's picture and as the game's own, on three backgrounds
with made-up letters, and on one with the Mac's real letters and both font sets. No area was found and no value read. Windows' real letters
were not tried.

## Goals

1. With the overlay in the picture, nothing LeafPeek draws moves or changes size because of what was read from that picture.
2. A window that opens is not hidden by a card.
3. The player is told what to share instead.
4. Everywhere else, every card, notice and dock stands exactly where it stands today.

## Non-goals

- Making a whole-screen share work as well as a window share. The dock and the warning can still cover something.
- Placing the overlay correctly over a windowed game in a whole-screen picture. Part A decided not to.
- The view's `share` field, the share page's change and the warning's words: part A.
- Hiding plugins' shapes for such a share: part A.
- `run --overlay` beside a `browser-app` that is given the whole screen.
- Any change under `leafpeek/platform/`, or a new dependency.

## Design

### The ways out

The first four were tried on both cycles, and on a window that opens under a card, in a scratch model outside the repository.

| Way out | Windowed game | Growing card | Window opened under a card | Cost |
|---|---|---|---|---|
| 1. Keep an area that LeafPeek's drawing hid | still cycles | ends | never found | Must be limited to pictures that hold the overlay: in LeafPeek's own capture, a window closed within 0.5 s under a card would push the card away for 3 s |
| 2. Keep the cards, but place them without regard to what is read | ends | still cycles | never found | Cards cover windows for as long as they are there |
| 3. **Draw no cards for such a share** | ends | ends | found | The player loses the cards on the game until they share the window. The plugins' web page still shows them |
| 4. Nothing (today) | cycles | cycles | never found | |

These were judged from the code, not tried:

- **5. Do not read under LeafPeek's drawing.** The host would have to learn from the overlay, perhaps on another computer, where everything
  was drawn at the moment of each picture: a new message, and matching two clocks. The window is still not found, so no cycle ends; only
  the reason given becomes right.
- **6. Do not move a card back to a place it left a moment ago.** The growing card never moves, so it does not help there. For the windowed
  game it only makes the cycle longer, and it changes where cards stand in every other case.
- **7. Say it in words alone.** The cheapest, and planned in part A. The cards go on moving until the player follows the advice.
- **8. Ask the system to leave the overlay out of every screen picture.** Platform code, so a person reviews it. It must be measured on
  both systems first; newer versions of macOS may ignore the request (an assumption). It would also remove the overlay from the player's
  own recordings and streams, and a window that hides from screen pictures over a game can look like a cheating tool.

### Advice: way 3 with part A's warning

When the view's `share` is `monitor` or `unknown`, the overlay draws the dock and the notices, and no cards and no shapes. The dock is
then LeafPeek's mark, Settings and Hide, with no chips: a chip comes and goes with its plugin's card (`leafpeek/host/screen.py:412`), so the
dock's width would otherwise still follow what is read. Problems are told by the notices, and the settings window lists every plugin. The
dock stands at its usual place without a minimap (182, 6 interface pixels), or where the player dragged it, and takes no account of `areas` or
`minimap_right`. The notices stand under it.

Then neither the dock's place nor its size depends on which windows are found. The interface's scale still does, but the host keeps the last
one when nothing is found (`leafpeek/host/host.py:352`). A plugin's problem can still bring a notice.

- `unknown` is treated like `monitor`, because it may be one.
- `browser` (a tab) and a `window` that does not match keep their cards, as part A says: the overlay is not in those pictures.

**What it costs:** the dock and the warning can still cover a title. With the dock alone, 4 of up to 300 made-up places left the window
never found. There the dock still followed the areas; standing still was not measured.

**It changes a decision.** Part A keeps the cards for such a share (the parent's spec, "Where the game sits in the picture";
`docs/design.md:2261`), and one of its tests asks for "a card still drawn" for `monitor` and `unknown`.

**Where to build it.** It needs `share`, which does not exist yet. Either part A takes it in and this item closes with it, or this item
waits for part A and follows it. The first is advised: it is one rule in the same place, and part A is not yet specified. Part C, which
brings the fault to players, already waits for part A.

### What does not change

With `share` absent or `null`, `window` or `browser`, the layout gets the same input as today. `leafpeek/host/overlay_layout.py` needs no
change, so no existing layout test changes: today `tests/test_overlay_layout.py` gives 134 passed, 3 skipped.

## Acceptance criteria

1. **The windowed cycle ends.** The made-up shop above, read by the real engine with the overlay painted into the pictures and `share`
   `monitor`, over 16 s by the test's clock: the window is never lost, and the places and sizes drawn never change. Without the fix, the
   same test sees the window lost at least 3 times.
2. **The growing cycle ends.** The same for the made-up inventory above, a picture each 0.2 s.
3. **A window opened under a card is found.** With `share` `monitor` and an inventory at (20, 150) opened at 2 s, the first picture after
   that finds it. Without the fix it is never found in 15 s.
4. **What is drawn.** For `monitor` and `unknown`: the dock without chips, part A's warning, no card and no shape. The dock's place and size are the same
   with no `areas`, with an area over it, and with a plugin whose card comes and goes.
5. **Nothing else changes.** For no `share`, `null`, `window` and `browser`, the cards' places equal today's for the same view, and
   `tests/test_overlay_layout.py` passes unedited.
6. `docs/design.md` (12.8), `docs/compatibility.md`, `docs/displays.md` and the `apps/overlay` record say what such a share draws.

## QA plan

To be posted on the item by the orchestrator, since this agent may not comment on it.

> QA plan
>
> What changes: if you share your whole screen instead of the game's window, LeafPeek's cards are not drawn over the game. You see its
> small bar and a warning telling you to share the game's window.
>
> 1. Share the whole screen with the game in a window, and open a shop. Expected: the bar and the warning, no cards, and nothing moves for
>    a minute.
> 2. The same with the game in full screen. Expected: the same.
> 3. Share the game's window instead. Expected: the warning goes, and the cards come back and keep clear of the shop.
> 4. With the window shared, look at the picture LeafPeek gets. Expected: LeafPeek's own drawing is not in it. Once on a Mac, once on Windows.
> 5. Play with `leafpeek run --overlay`, with no browser. Expected: the cards stand where they always did.
>
> Needed: the game, Chrome, and a program that joins a browser's share to the overlay; none is in LeafPeek before part C, so steps 1 to 4
> wait for one.
>
> Not tested: browsers other than Chrome, and a second screen.

## Risks

- **A window share might hold the overlay on Windows** if Chrome cuts the window out of a picture of the screen. Not known; QA step 4 checks
  it. If it does, this rule must cover `window` too.
- **A player may prefer moving cards to none.** The warning says how to get them back.
- **The measurements use made-up windows.** Letters were cells of one width, except in the one check with the Mac's letters.
- **The shares of made-up layouts are not a forecast** of how often a player meets the fault.

## Decisions needed

1. Is way 3 accepted, though it changes part A's decision to keep the cards?
2. Does part A take it in (advised), or does this item wait for part A and build it afterwards?
3. Does `unknown` count as a whole screen (advised)?
