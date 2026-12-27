# Spec

## Capability changes

Changed: `reading/item-descriptions`. A name that something may cut short is unread, in every look at it.

## Problem

The first words of one item's name can be another item's whole name. Where the picture's edge or something over the game hides the rest, `_first_line` ends the name at the first 12 empty columns, and `_name` gives the shorter item, with its ID. Before this change the further looks alone asked whether the line goes on (`_goes_on`).

Measured on main (3b51b9b1) with every such name of the tables, drawn whole and then cut 2 columns after the shorter name: 852 names that go on with a word (both letter sets together) and 895 that go on with "(F)" or "(M)". All 1,747 gave the shorter item under a window, and all 1,747 where the picture ends.

## Goals

- A white name is taken only where nothing may hide a next word, also in the first look.
- No name that reads rightly in the stored pictures is lost.
- What did not read says why.

## Non-goals

- An improved item's orange name. It counts only with its closing "(+N)", so nothing of it can be missing.
- A letter that a cover changes inside a name.
- A name on two lines.
- Reading a name whose end is hidden. The mouse has to be moved.

## Design

- **`_name` asks `_goes_on` of whatever name it would give**, whichever look found it. If the line may go on, there is no name, with the new code `end_hidden`.
- **In the game's own pictures there is no exception for names that no longer name begins with.** It would keep more names under a cover, but the item tables can lack a new item, and a wrong name is worse than none. No stored picture loses a right name by it.
- **In a browser's picture only a name that can be cut short is asked** (`_may_be_cut`, round 2): one that a longer name of the tables begins with, one of equipment for men or women alone that reads without its gender, or one that the tables lack. There the question did lose right names: a bright item behind the box takes the colours beside it out of the box's own.
- **`_goes_on` ends at the box.** It ended at the border only where the border's own colour is not one of the box's. Something dark behind the box makes it so, and then what lies beyond the box counted. Now the usual place of the border ends it: column 280, or 228 where the stats of equipment read. The game widens a box only for longer names.
  Scenery that is dark in some rows only makes a border of both kinds; at those two places any other colour in that one column makes it the border.
  In a widened box the next word begins before column 280 for every name of the tables that begins another's, so it is still seen.
- **A picture that ends beyond the box hides nothing.** The game puts a box one column from the picture's right edge.
- **How far a colour may be off:** 0 in the game's own pictures, and 16 in a browser's. In 997 recorded names made as Chrome sends them, the box alone was at most 14 off where the picture is lined up with the browser's blocks of colour, 22 a row off, 26 a column off and 29 both. A limit of 30 would let through two to four times as many covers.

## Acceptance criteria

1. Every name of the tables that begins another's, or that a "(F)" or "(M)" follows, is unread when a window or the picture's end cuts it 2 columns after the shorter name; drawn whole, it reads. Both letter sets.
2. The same under a strong glow, the pointer's hand and a white window, and in pictures as a browser sends them.
3. "Overall Armor LUK Scroll: Intermediate" reads over something dark, over scenery that is dark in places, and in a box at the picture's right edge.
4. The descriptions of all stored pictures are those of main, each read as the game's and as a browser's, and also as Chrome sends them from both systems at each of the four starts. The exception is the tests' cut-outs that end just after the name, or that lack the box's colour round it.
5. Each display has words for `end_hidden`.

## Risks

- In a browser's picture a new item that the tables lack, whose first words are another item's whole name, reads as that item when something hides the rest.
- In a browser's picture that is not lined up, a name that can be cut short stays unread beside a bright item behind the box: up to 11 in 997 places. None of the 84 recorded descriptions with such a name is lost.
- A cover of colours the see-through box can have after the name, dark blue or a plain dark grey, is not seen. Nothing can tell it from the box.
- Equipment whose stats do not read, whose name ends within 12 columns of its box's end and whose border is as dark as the box in every row, is unread when something bright lies beyond or the picture ends there. No stored picture shows it.
- A short name whose item's own glow begins just after it, outside the box's colours, no longer reads: the glow can hide a next word. No stored picture shows a name lost so.
- At the picture's right and bottom edge the pointer can lie just after a name. That name no longer reads until the mouse moves. No stored picture shows it.
