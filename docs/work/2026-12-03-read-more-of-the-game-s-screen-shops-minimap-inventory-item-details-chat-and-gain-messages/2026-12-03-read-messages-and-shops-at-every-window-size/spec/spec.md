# Spec: read messages and shops at every window size

## Capability changes

- `reading/status-bar`, `reading/shops` and `helpers/gain-messages` (changed): their gaps.

## Problem

The places of the messages and the shop were known for one size, and the interface at double size was not read.

## Goals

One rule for all sizes, not a table.

## Non-goals

Smoothed interfaces, and 800 × 600, which was not recorded.

## Design

Measured on `sizes-lg-2026-12-03`.

- **The shop** is in the middle of the picture. **The messages** are a fixed distance above the status bar and end 6 pixels from the right edge of the game's picture. A 4:3 picture in full screen has black bars, which are left out.
- Some pictures are moved by one pixel, together with everything in them.
- **At 1440 pixels tall and more** the interface is drawn at exactly double size. The picture is halved before anything is read, so readers need no change.

## Acceptance criteria

1. At each of the nine sizes recorded, the level is read in at least 80% of the pictures, the mesos message is read and never wrongly, and the shop's first rows are read where the shop was opened.
2. Nothing changes on the other recordings: their tests pass.
3. One picture takes less than 50 ms.

## Risks

- A dark place in the game could look like black bars. The messages would then be looked for in the wrong place, and not be read.
- In a picture moved by an odd number of pixels at double size, nothing would be read. This was not seen.
