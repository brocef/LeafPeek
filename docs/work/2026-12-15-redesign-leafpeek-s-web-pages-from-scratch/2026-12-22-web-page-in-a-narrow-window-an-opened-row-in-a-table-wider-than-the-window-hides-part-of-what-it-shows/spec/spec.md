# Spec: an opened row fits the part of the table in view

## Capability changes

None.

## Problem

An opened row is as wide as its table. Where the table is wider than the window, the right end of what the row shows is out of view: 29 to 83 pixels at a window 700 wide, 180 to 292 at 360.

## Goals

What an opened row shows is as wide as the part of the table in view, and stays there when the table is scrolled sideways.

## Non-goals

- The rows themselves, the table's title and its pager, which scroll with the table as before.
- A wide table inside an opened row, which scrolls by itself as before.

## Design

Style alone, in `web/library/src/styles.css`. A table with an open row is a size container, so `100cqw` is the width in view. The parts under a row are never wider than that less the cell's padding, and are `sticky` at its left. A table with no open row is no container, so its own width is worked out as before.

Container units need Chrome or Edge 105, Firefox 110 or Safari 16. An older browser leaves out the width.

A table with an open row no longer gives its own content's width to what is around it. The library's pages do not use that width; a page of a developer's own that is only as wide as its content would have to give the table a width.

## Acceptance criteria

1. At windows 360, 700 and 1280 wide, with invented data, nothing that an opened row shows directly ends outside the table's part in view, at either end of the sideways scroll.
2. Nothing on the page moves while no row is open, or while the table fits the window.

## Risks

Low: a style of the parts under a row alone.
