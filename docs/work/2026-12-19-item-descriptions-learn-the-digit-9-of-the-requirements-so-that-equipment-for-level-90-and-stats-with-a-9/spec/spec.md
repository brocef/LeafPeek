# Spec: the 9 of the requirements

## Capability changes

`reading/item-descriptions`: equipment with a 9 in its requirements is read with its stats. The gap goes.

## Problem

The small digits beside REQ LEV, REQ STR and so on have no 9. Equipment is read completely or not at all, so one 9 stops the whole description.

## Goals

- The 9 is in the shared set, taken from pictures of at least two items that agree on every pixel.

## Non-goals

- The digits of stat values and of changes: they have their 9 already (39 +3, 29 +8 and 69 +6 read today).

## Design

One more shape in `leafpeek/builtin/templates/requirements.json`. The set holds one shape per digit, whatever its colour, and a digit is read only when every pixel agrees. The reader does not change.

## Acceptance criteria

1. "90" reads where the pictures show it, in white (met) and in red (not met).
2. No digit's shape is another's, whole or with pixels hidden.
3. Nothing that read before reads differently, in the pictures on the Windows computer and in the Mac's recordings.
4. No committed picture shows a player's name.

## Risks

- The set is shared by the Mac and Windows. The 9 comes from Windows pictures; these digits are the game's own artwork, and the other nine are the same on both.
- The shape carries no colour, so a grey 9 (requirement not needed) would be read too. None was seen: grey rows have shown only 0.
