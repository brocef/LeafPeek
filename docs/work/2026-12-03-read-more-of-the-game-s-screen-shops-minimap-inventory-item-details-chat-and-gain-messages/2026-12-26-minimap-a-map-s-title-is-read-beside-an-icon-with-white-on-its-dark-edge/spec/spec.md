# Spec: a map's title is read beside an icon with white on its dark edge

## Capability changes

`leafpeek.capabilities/reading/more-panels` (changed): The Dimlit Path is no longer among its gaps.

## Problem

The title's lines are measured from the icon's right edge: the last column in which 25 of 37 rows are near black (`ICON_EDGE` and
`_title_left`, `leafpeek/builtin/minimap.py:55` and `:369` at c091627a).

The wreath's last column, 43, has only 23. The edge is found at column 42, so the lines are taken from column 44, where three white
pixels of the wreath stand in the street's rows. They count as ink that begins too early, and `title_lines` gives None.

The item of 2026-12-24 on the Windows letters thought that this icon was wider than others. It is not: its frame ends at column 43 too.

## Goals

The title reads beside this icon, in exact pictures and in both kinds of Chrome's.

## Non-goals

- Other reasons for an unread title, such as letters not learned.
- An icon with still more white on its edge. None is known, and it would give no map, not a wrong one.

## Design

`ICON_EDGE` becomes 20. Both readers use it, so one number mends both.

It lies between the wreath's 23 and the 0 found right of the frame in every stored picture. A dark box over the title's beginning can pass
for the frame at 20 rows as it could at 25. What refuses it stays the same: both lines must begin 5 to 8 columns after the edge, with
only the panel before them, and no street ends with another (`test_no_street_ends_with_another`).

Not chosen: counting white rows as the frame's too. A white box would then pass for the frame, which it cannot today.

## Acceptance criteria

1. The cut `minimap-title-174125` gives Hidden Street, The Dimlit Path with the Windows letters: exact, and through both kinds of
   Chrome's pictures at each of the 4 starts.
2. Over every stored picture in the owner's data folder on the Mac, each title and each reason is the same as before.
3. A box of any height from the icon's last columns over the first word of "Deep Ant Tunnel I" gives no map, beside a plain icon and
   beside the wreath, in black, dark grey, the panel's colour and white.
4. Covers and the pointer's hand over the wreath's title in a browser's picture give the whole title or none.

## Risks

An icon of a map that no stored picture shows could have near black pixels right of its frame. That would give no map, as today.
