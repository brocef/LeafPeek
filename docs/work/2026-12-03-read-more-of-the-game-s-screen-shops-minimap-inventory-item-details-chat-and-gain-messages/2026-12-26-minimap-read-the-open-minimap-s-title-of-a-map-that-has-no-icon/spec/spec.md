# Spec

## Capability changes

Changed: `reading/more-panels`. The open minimap's title reads on a map without an icon too.

## Problem

`_title_left` measures where the open title begins from the dark edge of the map's icon. Hidden Street, Marr's Forest has no icon, so nothing is dark there and its title is `unreadable`; dark scenery left of the panel can even pass for an icon's edge.

## Goals

- The title of a map without an icon reads, in the game's own pictures and in a browser's.
- A covered icon, or a covered beginning of a title, still gives no map.
- Every title that reads today reads the same.

## Non-goals

- Naming the other maps that have no icon. Nothing here depends on which they are.
- The minimized bar, which reads already.

## Design

Measured on the owner's two captures of Marr's Forest: the panel's white left border is one column, a darker column follows, and the ink of both lines begins 11 columns right of the border. Between them is the bare panel in every row that an icon would take. Beside an icon only 4 columns are bare.

- **`_bare_border`** looks, from the button to the left, for that border: white, then the darker column, then 8 bare columns, each whole in the 36 rows 19 to 54 below the button's top.
- **`_title_left`** then gives the border's column + 5, which leaves 6 columns to the ink, as beside an icon. The rules after it stay: where a line may begin, and that the street is whole. A dark edge right of the border, an icon's, goes before the border; one left of it is scenery.
- **In a browser's picture** the scene's colour mixes into the white column, so its brightness counts, and the darker column's colour has a limit of its own (`N_DARKER`). Measured in pictures made as Chrome sends them from both systems, at all four starts, over mixed and over strongly coloured scenery.

## Acceptance criteria

1. The cut of the owner's capture reads "Hidden Street", "Marr's Forest", also as either system's browser sends it, at every start.
2. Every title that the letters cover reads when drawn without an icon.
3. A box over the beginning of such a title gives no map, whatever its colour, height and place; nor does a covered icon.
4. Every stored minimap reads as on main.

## Risks

- Only one such map was seen. Another map whose title stands elsewhere stays `unreadable`.
- A cover of the panel's own colour from the darker column on cannot be told from a map without an icon. The rules on where a line begins and on the whole street then decide.
