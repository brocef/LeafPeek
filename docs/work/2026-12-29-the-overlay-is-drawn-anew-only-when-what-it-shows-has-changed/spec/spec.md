# Spec

"Look" here means one step of the overlay's loop. File names begin at `rust/`. Lines are those of 0716394fe.

## Capability changes

None. On a Mac the player sees the same overlay. On Windows one thing can differ, beside the game and at its edge (see "On Windows"); no record speaks of it. `capabilities.yaml` is empty.

## Problem

### What happens today

The request says that the whole overlay is drawn anew at each step. The code is a little better than that:

- The loop looks 20 times a second, or 30 with no limit (`host/src/screen` makes the shapes, `overlay/src/over_the_game.rs:197` is the loop).
- Each look makes all shapes anew and compares them with the last ones (`over_the_game.rs:173`). New ones are handed to the canvas at once.
- The same ones are handed over again after 0.1 seconds (`SAME`, line 24), so that the overlay stays above the game and goes when the game does.

What the canvas does with the same shapes differs:

- **Mac:** everything is drawn again. `Pane::put` marks each window as in need of drawing (`mac/src/canvas.rs:54`), for the drawing, each button and the settings window.
- **Windows:** nothing is painted, and no picture is handed over. `Layer::draw` finds no change (`windows/src/canvas.rs:64` to 82). But `stack` runs, and `moved` answers `Topmost` whenever nothing covers the game, so both windows are put on top again (`windows/src/stacking.rs:91`, `canvas.rs:340`).

So the 1.4 ms are a Mac's. On Windows only the placing is left to spare.

### What it costs on a Mac

From the measuring of 28 December, three runs of 30 seconds for each row. The overlay was drawn into memory, and only the window with the drawing, not the buttons' windows. Other work ran on the Mac.

| Scene | Screen | Drawings with new shapes | with the same | One of the same, ms | ms a picture |
| --- | --- | --- | --- | --- | --- |
| Ordinary play | not Retina | 1 to 8 | 245 to 271 | 0.6 to 1.0 | 0.4 to 0.6 |
| Ordinary play | Retina | 3 to 7 | 243 to 247 | 1.5 to 2.2 | 0.9 to 1.1 |
| A player's shop | not Retina | 57 to 68 | 209 to 216 | 0.8 to 1.6 | 0.5 to 1.0 |
| A player's shop | Retina | 50 to 52 | 213 to 216 | 2.9 to 3.1 | 2.0 |

Measured on 29 December for this spec, in a copy outside the repository: the parts of one look, in a tight loop at the processor's full clock, medians of 500, two rounds that agree within 6%.

| Part | A player's shop, ms | Hunting, ms |
| --- | --- | --- |
| The host's view (`Host::view`) | 0.038 | 0.029 |
| The same without what the overlay never reads | 0.011 | 0.005 |
| All shapes from the view | 0.019 | 0.015 |
| Comparing them with equal ones | under 0.001 | under 0.001 |
| Drawing the large window, not Retina / Retina | 0.38 / 0.89 | 0.24 / 0.78 |
| Drawing the 9 buttons' windows, not Retina / Retina | 0.26 / 0.31 | 0.25 / 0.30 |

In the whole loop the view took 0.20 ms a picture in play and 0.56 in a shop: colder memory, a lower clock, about two looks a picture, and a question to the disk for each plugin. These are the request's "about 0.4 ms".

## Goals

1. On a Mac, the same shapes at the same place are not drawn again, but for one safety drawing every 2 seconds (see Design).
2. The overlay lies, moves, hides and comes back as before, and as soon as before.
3. No old picture ever stays in sight after its contents changed.
4. On Windows, the two windows are put on top only when they do not lie right.
5. The view for the overlay leaves out what the overlay never reads.

## Non-goals

- **Proving or ending the flicker on Windows.** Its cause is not known.
- **Fewer looks.** 20 a second stay, and so does the look at the game each 0.1 seconds.
- **Drawing only the changed buttons on a Mac** when some shape changed. In play that is 1 to 8 drawings in 30 seconds, about 0.25 ms each.
- **A new way of drawing on Windows.** It already paints only what changed.
- **`leafpeek overlay`'s views.** They come from another program and keep all their fields.

## Design

### What decides what is on the screen

Everything in this table is looked at before a drawing is spared. "Shapes" means that it is part of the shapes' own values, which are compared whole: every kind of shape derives its comparison from all its fields (`system/src/drawing.rs:64` to 318), so a field added later is compared too.

| What | Where it comes from | How a change is noticed |
| --- | --- | --- |
| Texts, prices, colours, sizes, places, opacity, faces | `host/src/screen/drawing.rs:77` | shapes |
| An item's picture | `icons.rs:43`; its pixels are compared, not its number (`system/src/drawing.rs:183`) | shapes |
| The toolbar, its dots, the settings window, a card that is dragged, folded or scrolled | `drawing.rs:187`, `:246`, `:363` | shapes |
| What a button does | `Button.action`, `drag` | shapes, though it is not seen: a click must do the newest |
| A faint card under the mouse | the pointer, asked at each look (`drawing.rs:63`) | shapes |
| The FPS number, at most one a second | `pace.rs:17` | shapes |
| The countdown of Capture, "Click again to shut down", ages such as "5 min ago", reports that end after 10 seconds, cards that wait 3 or 60 seconds | the clock, at each look | shapes |
| An error in red | `over_the_game.rs:167` | shapes |
| The game's place, size and window, and the scale that follows from them | `GameWindow`, compared whole (`over_the_game.rs:173`) | the window |
| Pixels to a point of a Mac's screen, and the main screen's height, from which places are counted | macOS (`mac/src/canvas.rs:141`) | **not compared today**; healed by the next drawing |
| The layer and the order, whether something covers the game, whether it is on the screen | asked each 0.1 seconds (`canvas.rs:198`, `:168`) | asked as before |
| Whether the drawing succeeded | a font or picture that macOS did not give, or a picture that it says it did not draw (`mac/src/draw.rs:50`, `:256`, `:263`) | **not noticed today**; healed by the next drawing |
| Whether it was drawn at all | macOS asks a view to draw some time after it was marked (`mac/src/views.rs`, `drawRect:`) | **not noticed today**; healed by the next drawing |
| Whether a button is held, on Windows | `Layer::painted` (`windows/src/canvas.rs:64`) | as before |

The shapes are still made at each look. That is why nothing that moves with time can be missed: nobody has to know what depends on the clock. A price beside an item can be old only if the shapes themselves are, and this change does not touch how they are made.

The three rows in bold are the new danger: today's drawing ten times a second hides such faults. The design below looks for all of them.

### The question to the canvas

`system::Canvas` gets one function with an answer of its own:

    /// The shapes and the window are those of the last `show`. Puts what is shown where it belongs among the other windows, or hides it, as `show` does, without
    /// drawing. False when it has to be shown again.
    fn keep(&mut self, window: &GameWindow) -> bool { false }

`Overlay::step` decides so:

1. Shapes or window differ, or the overlay was hidden by the loop: `show`, at once.
2. The same, and the last look at the game was less than 0.1 seconds ago: nothing, as today.
3. The same, and 0.1 seconds are over: `keep`. If it says false: `show`, in the same step.

A canvas without a `keep` of its own is therefore shown everything as today. That holds for Windows and for the stand-ins in the tests and the answer book.

### On a Mac

`keep` does this, in order:

1. **Not in sight** (hidden, closed, never shown): false. `show` then looks at the game and shows or hides, as today.
2. **The game is gone,** minimized or on another desktop: hides through `hide`, as `show` does, so that a drag ends too, and says true. The next look comes to 1, so the overlay is back within 0.1 seconds of the game, as today.
3. **What was drawn may not hold:** false, when any of these is so:
   - the main screen's height or a window's pixels to a point differ from those at the last `show`;
   - one of the windows in use does not stand where it stood after the last `show`, or is not visible. The place is read back from macOS then, since macOS may round it;
   - directly after the last `show`, macOS had a window more than 1 point away from the place that was asked for. Else a window that macOS put elsewhere would count as in place;
   - a font, an icon's picture or a place to draw was not given while something was drawn, or macOS said that it did not draw a picture;
   - a view that was marked for drawing has not drawn since the last `show`. Scroll areas draw nothing and are never marked, so they are left out;
   - the last `show` was 2 seconds ago.
4. **Otherwise** all windows in use are put in their order with the same calls as today, and it says true. This is needed also when nothing covers the game: macOS may bring the window of a button that was clicked before the settings window (an assumption; today's order at each drawing would hide it).

`keep` has an `autoreleasepool` of its own, as `show` has: what macOS makes for the questions is let go at each look.

Where macOS does not have a view draw at all, as perhaps behind a locked screen, `keep` goes on saying false. That costs what it costs today, and nothing old can stay.

**The safety drawing every 2 seconds** departs a little from the request's words. LeafPeek cannot see everything that can spoil a window's picture, such as waking from sleep or another colour profile. Today such a fault lasts 0.1 seconds; without the safety drawing it could last until a shape changes, which in quiet play can be long. It costs a twentieth of what the drawings of the same shapes cost today. That macOS loses a picture in such a case is an assumption, not seen.

### On Windows

`WinCanvas` gets no `keep`. For the same shapes `show` already paints nothing, puts a moved window back, and paints all after a failure, a new scale or a new size (`canvas.rs:51` to 85). Copying and comparing the shapes costs a few thousandths of a millisecond.

Only `moved` changes, for a game that nothing covers and with no other LeafPeek beside it. It says `Stay` when all of these hold:

- both windows lie above the game, both are topmost, and the controls lie above the drawing;
- no other window above the drawing touches the game's area. One counts when it is visible, not minimized, not hidden by Windows ("cloaked"), and shares at least one pixel with the area, or when Windows does not say where it is. Windows that let clicks through count too.

In every other case it says `Topmost` as today. Today ours are raised at each drawing so that they rise above another program's topmost window that does not cover the game (`test_alone_they_are_made_topmost_at_every_drawing_even_in_place`), and they still do whenever that window lies over any of the game.

**This is not quite the same for the player.** Another program's window that does not touch the game may now stay above ours. The two do not meet, but that window's shadow, which Windows draws outside its place, may fall on the overlay at the game's edge.

The rules for a covered game and beside another LeafPeek stay as they are; both have their `Stay` already.

**The flicker.** That asking for the top at each drawing causes it is a guess. Against it stands that the version before the faster pace did the same ten times a second, and the owner named no flicker then. Where another program keeps a window over the game that always lies above ours, Windows is still asked each time, as today. The flicker's own item stays open.

### After each event

| Event | What happens, and how soon |
| --- | --- |
| Something else in front of the game, or the game clicked | the order is made right within 0.1 seconds, as today |
| The game moved or changed size, or went to another screen | another `GameWindow`: `show` at the next look |
| Another scale of the same screen | Mac: `keep` says false. Windows: as today |
| Hidden and back | `show`, never `keep` |
| A drawing failed | Mac: `keep` says false. Windows: both windows are hidden and all is painted at the next `show`, within 0.1 seconds, as today |
| Sleep | Mac: within 2 seconds at the latest. Windows: as today, where nothing was painted again either |
| The game's window made anew | another number in `GameWindow`: `show` |

### Preparing the contents

**Spared:** the overlay of `leafpeek run` asks for a view of its own, without `settings`, `declarations`, `values`, `not_needed`, `silent` and `unsaved`, and for each plugin without `settings`, `started`, `own_page`, `web_panel`, `overview`, `data` and `explains`. The overlay reads none of them while the view has `earlier`, which this host always sends (`overlay/src/settings.rs:279`; the others by a search for every field that is read). Nothing is kept from one look to the next, so nothing can grow old. In the trial both views gave equal shapes, and 72 to 82% of the view's time went.

One thing moves with it: the log's line that a plugin's own page cannot be read (`host/src/core/view.rs`, `page`) comes when a web page asks for the view, and no longer because the overlay does.

**Not worth it:**

- Keeping the whole view until something changed. It holds ages, notices that end, and shapes that follow a picture. A forgotten one would leave an old price, to save at most 0.01 ms at full clock.
- Keeping the shapes. They cost 0.02 ms and depend on the clock and the mouse.

### How it is measured

- **Before and after, one look:** the table above, by the same program. It times `Host::view` and `Screen::shapes` for a host that read stored pictures, and draws the windows into memory (`mac::in_memory` without its last step). It needs no game, no window and no permission.
- **How often:** the program of 28 December, with a canvas in memory whose `keep` follows the Mac's rule. It counts drawings and cycles in the whole loop. It calls `leafpeek run` inside itself, with a stand-in for the game and a folder of its own.
- **Not measured by either:** what macOS itself needs to put real windows together, before or after. The true saving may be larger.

### How sameness is tested

- **By a model, on every system.** Two overlays get the same long sequence by chance: shapes that change in one field, moves, sizes, time, the game that goes and comes back, and failures. One canvas draws always, the other has a `keep`. Both canvases are told of the same game and the same failures; none hides or fails by a chance of its own. After each look both must have the same on their "screen". **This proves `Overlay::step` alone.** That a Mac's `keep` answers rightly rests on criteria 4 and 5.
- **Field by field.** For each kind of shape, each field is changed alone, and `show` must be called at that look.
- **The Mac's decision** is a function without a call of the system, tested for each reason alone.
- **With real windows on a Mac,** over a made-up game, in the tests that a person starts. They ask no permission. The tests reach the windows through small functions of `MacCanvas` that only they use: how often each view drew, one window moved, one brought to the front, and why the last `keep` said false.
- **Over the real game,** the test `by_hand` counts `show` and `keep`, with the reason for each false. A `keep` that always says false would else go unnoticed: all would look right, and nothing would be spared. A person starts it.
- **On Windows,** `moved` by a table of cases and the answer book, then the live tests.

## Acceptance criteria

1. In the model test, 100,000 looks by chance give the same screen with and without `keep`, at every look. Both canvases get the game's state and the failures from the one sequence.
2. For every field of every kind of shape, and of `GameWindow`, a change of that field alone leads to a `show` at that very look.
3. With a `keep` that says true, 100 looks with the same shapes over 5 seconds call `show` once. With one that says false they call it as often as today.
4. The Mac's decision says "show again" for each reason alone: another height of the main screen, other pixels to a point, a window elsewhere than after the last `show`, one that stood more than 1 point from the place asked for, one not visible, something not given while drawing, a view that has not drawn, 2 seconds. With none it says "keep", also for a place that macOS rounded by up to 1 point.
5. With real windows on a Mac, at places with fractions: 20 calls of `keep`, with a `wait` between them so that macOS could draw, draw nothing (the views count their drawings); after a button's window was brought to the front, one `keep` restores the order that `windows_in_order` checks; after a window was moved, `keep` says false; once the made-up game is gone, `keep` hides all, and says false at the next call.
6. `moved` says `Stay` with both windows in place and nothing else over the game, and `Topmost` in each of these: one not topmost, the two exchanged, both below the game, and another visible window above ours that shares one pixel with the game, that lets clicks through, or whose place is not known; and the same window between our two. It says `Stay` also with each of these: a window over the game but below ours; a hidden, a minimized and a cloaked one above ours; and one above ours that only touches the game's edge, with no pixel shared.
7. In the answer book's 4,000 cases of `moved`, Rust differs from Python in exactly the 417 where Python says `Topmost` and a second, separately written form of the rule says that they lie right (counted for this spec).
8. The overlay's shapes from the smaller view equal those from the whole one, for a host with every built-in plugin and one more that sends all that a plugin can. The test first sees that the whole view holds each name that is left out, with something in it. And the 34 cases of the answer book `host-loop.jsonl` whose views have `earlier` give equal answers when these names are put in, with odd values. (None of the book's views holds one of them, so taking them out would prove nothing.)
9. Whole loop on a Mac, 30 seconds, ordinary play: at most 18 drawings with the same shapes (243 to 271 before). Drawings with new shapes are as many as before, within the spread of three runs. `Host::view` for the overlay takes less than half of its time before.
10. All tests pass on the Mac and on Windows, with Windows' live tests of the overlay. No package is new.

## Risks

- **An old picture that stays.** The worst fault here. It needs a cause outside the table above; on a Mac the safety drawing ends it after 2 seconds.
- **A button that takes a click at an old place.** Its place is a shape, and the place that macOS gives is compared too.
- **A field that the overlay reads later, but the smaller view lacks.** The names stand in one list, and criterion 8 fails.
- **Another program's window on Windows that `moved` judges wrongly.** Then ours lie below it where they lay above it. Whatever Windows does not tell counts as in the way. The Windows part is one commit of its own, so that it can be taken back alone.
- **A `keep` that never says true.** Then nothing is spared, and nothing looks wrong. The count over the real game shows it.
- **Real windows may behave otherwise than the tests' made-up game.** Only play shows that, on both systems.
