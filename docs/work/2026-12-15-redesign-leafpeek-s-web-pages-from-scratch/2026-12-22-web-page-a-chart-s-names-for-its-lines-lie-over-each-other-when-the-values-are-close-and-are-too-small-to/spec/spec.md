# Spec: the names of a chart's lines

## Capability changes

None.

## Problem

- `web/library/src/parts/Chart.tsx` drew each reference's name inside the plot, 3 units above its line, whatever else was there. Two lines
  of one value had their names in one place, and close values nearly so.
- The whole plot was one drawing 600 units wide, stretched to the page. In a narrow window its words shrank with it: a name was 7
  pixels high at 700 pixels.

## Goals

- No name lies over another or leaves the chart, whatever the values.
- Lines of one value share one name.
- Words and dots keep their size at any width, and no name covers a point.

## Non-goals

- The overlay: it draws no chart, only a line that points to the web page (`leafpeek/host/overlay_layout.py`, "Open the web page for the chart").
- What a plugin sends.
- An opened row as wide as its table instead of as the window: see Risks.

## Design

- **A column for the names**, to the right of the plot, as wide as the longest name and at most half the chart. A longer name ends in
  "…", with the whole name and value on hover.
- **Heights:** each name stands at its line's height, or is moved just as far as the others need. A short thin line joins it to its own.
- **One value, one name:** "Highest and Lowest 45.82". A figure that all end in is written once. The names' own letters are not
  changed, since a plugin's name can be a proper name.
- **Sizes in pixels:** the plot is 240 pixels high at any width, or higher when its names need it. Only the lines between points and the
  band stretch with the width.

## Acceptance criteria

1. Two references of one value give one name that says both.
2. For any values, the names' places are at least one name's height apart and inside the chart, in the order of their values.
3. At 1200, 700 and 400 pixels the names are drawn at one size.
4. Hover, the arrow keys, ranges, `clip` and the chart's accessible label work as before.

## Risks

- In a table wider than its window, an opened row is as wide as the table, so the chart's names can lie to the right of what is in view until
  the table is scrolled. It was so before.
