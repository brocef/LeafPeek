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
- **Reading the maker's line.** That it is there is seen (condition 7); the name in it is not read, kept or shown.
- **The other places that use the two points** (the Market Analyzer, letter learning). They have their own rules.

## Design

**The evidence is the hand itself.** `equipment_numbers` already says where the mouse points (`mouse`, by `descriptions._mouse`): only when exactly one hand is in the picture, in a form whose tip is known, within 2 pixels of one of the two places. They are 24 rows apart, so it is never in doubt which one.

**Checked on the recordings** (7,958 pictures): away from the picture's edges, 6 descriptions with the line had the hand at the higher place, and 643 without it at the lower place. None had it at the other. In 9 no hand was found.

**The other evidence was weighed and is not enough:** the item's picture in the description is the same for a look-alike, and that a picture is the only one in its tab says nothing of a hidden slot.

**The rule.** What was certain without the hand stays exactly as it is. Only where the hand hides a slot, or both slots fit, the slot at `mouse` gets the name, if all of this holds:

1. The hand and the description were at the same place in the picture before. A description can be a picture late, and a hand that moved up by 24 rows then looks like a maker's line.
2. The slot showed, before the hand came, the picture that the description has (changed in round 4: what it shows now is not enough by itself).
3. Wherever the hand leaves that part of the slot free, it still shows exactly that, with 12 pixels of the item at least. So no other window lies over the slot.
4. The picture before said the same slot and name, as for every name of the mouse.
5. Only new pictures count for 1 and 4. One that is sent again, or is the same to the last pixel, says what the one before it said.
6. The description is not of the time before the list changed. When a slot, the scroll bar or the tab changes, the description that shows gives no name by this rule until it has gone, says another name or hangs elsewhere. The same holds for a description that comes within two looks after such a change (round 4). Only what the description's box can cover is left out of the comparison: it begins 37 rows above the name.

7. **The box agrees with the hand** (added 2026-12-28, implement round 3). With a maker's line the box reaches 24 rows higher, and the maker's name stands there in orange. So the picture itself says whether the line is there. The hand at the higher place counts only with the line, and at the lower place only without it. Where that is not certain, as over a very dark part of the game, the hand names nothing. Orange counts as the maker's name only where it lies as one: in one line of letters, in the middle of the box. Any orange without a whole line leaves it uncertain (round 4).
8. **Nothing is learned by this rule** (round 4). The name is given to the slot while the mouse rests there, and to no picture for good.

Where one of these does not hold, the answer is main's.

## Acceptance criteria

1. With the line, at 231 places of the hand, an item above a different one is named wherever condition 3 can hold, both when the description comes with the hand and when the hand came first; never fewer than on main.
2. In each case with a look-alike in the other slot, or an item that came under the hand, the slot that the mouse is not on is never named.
3. A hand that moved up by 24 rows from a late description names nothing.
4. The recorded pictures read as on main, but for names that the hand now gives.
5. The time for a picture does not grow noticeably.
6. After the list has changed under a resting mouse, this rule names nothing by the old description, however long it stays.
7. By this rule a picture given again names nothing that the picture before it did not.
8. A late description never gets the *other* of the two slots named by the hand, however long it stays: the box says which one it hangs from. In the slot itself a look-alike can have taken the item's place. Then the late description names nothing if the list was seen to change in the look in which it came, or in one of the two before (corrected in round 4; see "Risks" for what is left).
9. No picture gets a name for good by this rule (round 4).

## Risks

- **The line was recorded six times with the hand away from the edges.** A hand elsewhere names nothing, so a wrong measure would lose names, not give wrong ones.
- **A list that is scrolled under a resting mouse** can show a look-alike in the slot while the description is still of the item before. This rule names nothing then. Main's own rule, where no slot is in doubt, gives the look-alike the name for as long as the old description stays, as 0.2.0 did; that is left as it is (implement round 2).
- **A description that comes three pictures late,** first seen when the hand has already moved by exactly the 24 rows, would name the wrong one of the two slots. Condition 7 closes it.
- **Two ways to a wrong name are left,** since no picture tells them from a right one. A description of the time before the list changed can come three looks after the change or later, and stay for three. And an item can give way to a look-alike in the same slot, where the hand hides the difference or there is none, while its description still shows. The wrong name goes when the game shows the right description.
