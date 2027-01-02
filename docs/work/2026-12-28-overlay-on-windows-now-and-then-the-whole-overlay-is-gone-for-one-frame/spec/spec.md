# Spec: the overlay does not strive for the top with another program's see-through window

Written on 2 January 2027 after the mend, which the owner asked for while testing: the cause was looked for and mended in one go on Windows. It says what was decided.

## Capability changes

None. The records of the overlay say that it stays above the game, and it still does.

## Problem

The whole overlay, toolbar included, was gone for one frame again and again. The log of a trial overlay on the owner's PC showed the cause: another program had a topmost window of the whole game's size that lets clicks through. At nearly every look it lay above LeafPeek's two windows, and LeafPeek rose above it, about 8 times a second (731 times in 106 seconds). When the owner switched that program's overlay off, the window, the rising and the flicker were all gone. In that time no window was hidden, the game was never lost, and no drawing was empty.

The rule came from `touches` in `rust/windows/src/stacking.rs`: a window that lets clicks through counts there. The change of 29 December (4cff883a4) stopped the rising only where no such window lies over the game.

## Goals

Two programs that both want the top do not change places again and again.

## Non-goals

- The gap of one look when the player switches programs (Windows' own switcher over the game).
- A Mac: there the overlay has a fixed level, and nothing is placed anew at each drawing.
- Windows that take clicks, or that touch the game's area only at its edge: as before.

## Design

`Contest::eased` comes after `moved`. Where both of the overlay's windows are topmost and in order, and only windows that let clicks through lie above them, they rise once for each such window that is new, and at most once in 10 seconds for all together. Anything else is placed as `moved` says, at once. A window that is gone or hidden is forgotten. The time is handed in.

Turned down: never to rise above such a window, since one that lies still would then draw over the overlay for good.

## Acceptance criteria

1. With a see-through window that puts itself on top again and again, the overlay is placed anew at most once in 10 seconds (unit tests), and on a real Windows screen at most once in 4 seconds of drawings, where the stacking of before is placed at each (live test).
2. A program that makes its window anew at each look causes at most one rise in 10 seconds.
3. The overlay's windows that are not topmost or in the wrong order are put right at the next drawing, whatever lies there.
4. A window that takes clicks and covers the game, the game itself topmost, and another LeafPeek's overlay are met as before.

## Risks

- **The other program may draw over LeafPeek's overlay,** when it raises itself once more after LeafPeek's rise. Accepted.
- **That the contest is what the owner saw** rests on the trial with the other program switched off. The live test shows that the contest is gone; in neither half did a look at the screen find a gap.
- Should Windows give a new window the same number between two looks, it is taken for the old one, and one rise is missed.
