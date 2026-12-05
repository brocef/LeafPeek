# Spec: remember the overlay's text size, and its places for each resolution

## Capability changes

None: it makes the existing overlay remember more.

## Problem

`leafpeek/host/screen.py` saves one set of places for every size of the game's picture, and does not save the text size.

## Design

`overlay.json` holds `text_size`, and `places` for each size of the picture, such as `2560x1440`. A size that was never seen starts with the usual places. The text size is one for all, since text already grows with the game's interface.

## Acceptance criteria

1. The text size is the same after a restart, and plugins are told about it.
2. Moving something at one size changes nothing at another, and each comes back after a restart.
3. A damaged file, or one in the old format, is ignored.

## Risks

The project owner's file is in the old format. It is converted by hand, once.
