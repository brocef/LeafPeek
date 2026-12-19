# Spec: pair a description with a row only when the owner's line cannot change the row

## Capability changes

- `leafpeek.capabilities/tools/description-font`: a picture whose pointer row depends on the owner's line is not taken, and
  says so among the reasons it lists.
- `leafpeek.capabilities/tools/development-reports`: a name line is kept as a sample only when its pairing does not depend on
  that line.

## The fault

`descriptions._name_line` pairs a description's white name ink with the text of the shop row or inventory slot at one point:
`HOVERED` from the description's dot. `HOVERED` is measured from the box's top. A box with a line above the name naming the
player who made or first owned the item begins `OWNER` (24) rows higher, and then the pointer is 24 rows above that point. The
line is not read, so a box with it can be paired with the row below the pointer's. `hovered_points` (the scroll-price item,
commit 45a67b7, on main) already gives both points, and the Market Analyzer's price check uses it. `_name_line` does not.

## What was measured (2026-12-18, the Windows PC)

The data, all in the data folder, read only:
- 1,661 frames: the 917 frames of `recordings/` and every task result's frames;
- `analyse` with every built-in extension and the windows letters, then `_name_line` on each frame.

Today:
- 1,418 frames show no description;
- 114 have no row or slot under the mouse that shows its text;
- 78 have a name that is not white;
- 21 have a box at the frame's edge;
- **30 pairings**, in 21 distinct (name, sample) pairs.

At both points:
- **16 pairings give the same one text at both points.**
- 14 do not. In 11 of them the higher point is on no row; in 3 it is on another row.
- In all 14, the box's tint reaches only 10 to 12 rows above the name, so the box has no owner's line and today's pairing was
  right.
- One box has the line: the tint reaches 35 rows above the name (`win-fonts-descriptions-3`, Fairy Wand). Its two points give
  the same text.

Today's pairing was therefore right in every one of these 30. The rule below keeps 16 of them.

**Kept samples and committed lines.**
- `samples/bold14` has 73 samples. Five of them match a pairing above, all right.
- All 73 and the 79 committed windows bold14 lines were learned together (`description_font.learn`): no clash, 150 taken.
- Two were not taken. I looked at both, and each shows one of its candidates, so each was paired with its own row:
  - sample 2, "One-Handed Axe Attack Scroll: Intermediate", has touching letters;
  - sample 42, "Overall Armor DEX Scroll: Intermediate", fits no candidate because a white bar touches its end.
- No letter or sample on this PC came from a wrong pairing, so no template changes. The Mac's samples were not checked here.

## Decisions

- **D1. Both points, the same text.** `_name_line` reads the texts at both of `hovered_points`' points. It pairs only when
  each point gives exactly one text and the two are the same. Otherwise it says "the pointer's row depends on the owner's line".
  - The rule asks for the same text, not the same row. Two rows showing the same name name the same item, so the ink is that
    name whichever row the pointer is on.
  - This keeps a box with the line whose two points fall on two rows of the same item (the request's Blue Arten case), and
    the Fairy Wand box.
  - It also covers a higher point on no row: with the line, the pointer would be there, over no row, so the lower row cannot
    be trusted.
- **D2. The order of the reasons stays.** "No row or slot under the mouse shows its text" and "several rows or slots under
  the mouse" are decided at the lower point, as today. The new reason comes after them, so every frame refused today is
  refused for the same reason.
- **D3.** Nothing else changes: the Market Analyzer's check, `HOVERED`, `OWNER` and the reader's own name reading.

## Criteria

1. On made pictures:
   - a box without the line whose higher point falls on another row is refused with the new reason;
   - one whose higher point falls on no row is refused with the new reason;
   - one whose two points fall on two rows with the same text is paired;
   - a box with the owner's line over the right row is paired only when its lower point's row shows the same text.
2. The 1,661 frames again: 16 pairings, each one of today's 30, and the other 14 refused with the new reason.
3. The capability records say it; the full suite passes; `check-rules` exits 0; `tcw validate` reports no errors.

## QA plan

1. (By use.) In development mode on Windows, samples keep being kept while hovering shop rows and slots; fewer than before.
