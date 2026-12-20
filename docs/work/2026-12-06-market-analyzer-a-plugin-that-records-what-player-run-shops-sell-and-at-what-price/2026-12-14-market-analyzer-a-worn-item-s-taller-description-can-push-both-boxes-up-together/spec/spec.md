# Spec: a description moved together with the worn item's box is not trusted for its place

"The pair" is the hovered item's description and the worn item's, which the game shows beside it. Distances are in the interface's pixels.

## Capability changes

None. No capability says what `at_edge` means.

## Problem

When the pair does not fit, the game moves both boxes. Only the worn item's box then reaches the picture's edge, so only that one says `at_edge`. The hovered one's place still counts
as a sign of where the mouse is (`hovered_points`), and it is wrong.

- Seen sideways in 47 of the 495 pictures shared from Chrome on Windows, and in 132 own captures from a Mac. The implement round has the counts.
- The Market Analyzer's verdict (`_verdict`) asks only the hovered description, and the learning of letters (`_name_line`) measures only the hovered box.

## Goals

- The hovered description's `at_edge` is True also when the worn item's box beside it touches the edge, or may.
- Nothing else that is read changes.

## Non-goals

- Working out where the mouse is after a move.
- The limit of 8 pixels, and how one box's edge is measured.

## Design

**Where: in the reader.** The verdict, letter learning and other people's plugins all need it, and a plugin cannot see a box whose dot is hidden. `_name_line` measures on the whole picture
itself, so it asks the same function.

**What `at_edge` means afterwards:** the game may have moved this description away from the mouse, because its box, or the worn item's box beside it, reaches near the picture's right or
bottom edge.

The worn item's own description says it of its own box alone.

**How the pair is known:** the worn item's dot is exactly `BESIDE` (238) columns right of the hovered one's. Its height is not asked: the names stand level or 24 rows apart, and a box at
another height would still be the worn item's.

| The worn item's box | Answer |
|---|---|
| Its dot is seen | Its own `at_edge`, which is also True where its width is not known |
| Its dot is not seen, its white line is | Not trusted: how far it reaches is not known |
| Cut by the picture's right edge | Not trusted: its dot, or its white line up to the picture's edge, shows it |
| Under the hand | One hand cannot hide both the dot and the line, which is at least 112 rows lower. Mostly the whole reading is `covered` already |

## Acceptance criteria

1. Made pairs, in own capture and from a browser: the hovered one is "at the edge" when the worn item's box is at the right or the bottom edge, at all three heights, and free when neither is.
2. The same for a worn item's box without its dot, and for one that the picture cuts.
3. `_name_line` gives no line in these cases.
4. In the 495 browser pictures and the own captures with a description, only the hovered one's `at_edge` changes. Each change, or 20 of them, is looked at.
5. The Market Analyzer's pairs and verdicts lost are counted with the real plugin.
6. Each part of the rule, broken once, makes a test fail.

## Risks

- A white line of exactly that width and place in the scenery would cost a verdict, never give a wrong one.
- A push upwards has still not been seen. The rule covers it, in made pictures only. `tasks/worn-item-taller-description.yaml` stays open: it can still show whether the game moves both boxes
  up together, or only the taller one. In the second case the rule refuses more than it must.

## QA plan

- **Product change:** where the game moved both descriptions because the worn item's did not fit, the Market Analyzer gives no verdict.
- **Should not change:** everything else that is read, and the verdict where both descriptions fit.
- **Needed:** nothing from the game.
- **Not tested:** a push upwards, which no picture shows.
