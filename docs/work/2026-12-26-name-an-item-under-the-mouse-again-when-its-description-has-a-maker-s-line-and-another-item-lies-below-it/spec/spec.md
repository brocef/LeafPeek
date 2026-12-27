# Name an item under the mouse again when its description has a maker's line and another item lies below it

## Capability changes

`leafpeek.capabilities/reading/learned-items` changes: its text says when the item under the mouse has a name, and when not.

## Problem

A description hangs at a fixed distance below the mouse. With a line that names the item's maker it begins 24 rows higher, and that line is not read. So a description leaves two places for the mouse, 24 rows apart (`hovered_points`, `leafpeek/builtin/descriptions.py`), and these can lie in two slots.

`Learner._under_mouse` (`leafpeek/engine/learning.py`) gives no name while the hand hides one of the two slots. The hidden slot could hold the item, and the other one only look like it. That is right as far as the description goes, but it takes the name from an item whose description has the line, since the hand reaches into the slot below.

## Goals

- Such an item gets its name again in LeafPeek's own pictures.
- No look-alike gets a name in any case that the stricter rule closed.

## Non-goals

- **A browser's pictures.** The hand's place is not read there exactly, and 0.2.0 named nothing there. `Pointing` stays as it is.
- **Reading the maker's line.**
- **The other places that use the two points** (the Market Analyzer, letter learning). They have their own rules.

## Design

**The evidence is the hand itself.** `equipment_numbers` already says where the mouse points (`mouse`, by `descriptions._mouse`): only when exactly one hand is in the picture, in a form whose tip is known, within 2 pixels of one of the two places. They are 24 rows apart, so it is never in doubt which one.

**Checked on the recordings** (7,958 pictures): away from the picture's edges, 6 descriptions with the line had the hand at the higher place, and 643 without it at the lower place. None had it at the other. In 9 no hand was found.

**The other evidence was weighed and is not enough:** the item's picture in the description is the same for a look-alike, and that a picture is the only one in its tab says nothing of a hidden slot.

**The rule.** What was certain without the hand stays exactly as it is. Only where the hand hides a slot, or both slots fit, the slot at `mouse` gets the name, if all of this holds:

1. The hand and the description were at the same place in the picture before. A description can be a picture late, and a hand that moved up by 24 rows then looks like a maker's line.
2. The slot shows, or showed before the hand came, the picture that the description has.
3. Wherever the hand leaves that picture free, it is still there, and it is somewhere. So no other window lies over the slot.
4. The picture before said the same slot and name, as for every name of the mouse.

## Acceptance criteria

1. With the line, at 231 places of the hand, an item above a different one is named wherever condition 3 can hold, both when the description comes with the hand and when the hand came first; never fewer than on main.
2. In each case with a look-alike in the other slot, or an item that came under the hand, the slot that the mouse is not on is never named.
3. A hand that moved up by 24 rows from a late description names nothing.
4. The recorded pictures read as on main, but for names that the hand now gives.
5. The time for a picture does not grow noticeably.

## Risks

- **The line was recorded six times with the hand away from the edges.** A hand elsewhere names nothing, so a wrong measure would lose names, not give wrong ones.
- **A list that is scrolled under a resting mouse** can show a look-alike in the slot while the description is still of the item before, for one picture. That holds for each name the mouse gives, also in 0.2.0 and on main where no slot is hidden.
