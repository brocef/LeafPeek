# Level digits 7 and 8

## Capability changes

`reading/status-bar` changes: levels with a 7 or an 8 now read (on every computer, since the digits are artwork).

## Problem

`leafpeek/builtin/templates/level.json` held the digits 0 to 6. At level 47 and 48 the level never read, so no EXP change
was accepted and the Progression Tracker counted no EXP gained (the owner, on Windows, 2026-12-14).

## Goals

1. `level.json` gains 7 and 8 from the two recordings whose labels the owner checked, every other digit unchanged.
2. A test reads level 47 and 48 from crops of those recordings' status bars.

## Non-goals

- The 9, until a recording shows it (the same steps then).
- Counting EXP while the level is not read: not safe (a level-up that cannot be seen looks like EXP lost). The tracker's
  wording is its own item.

## Design

docs/recordings.md, "A new level digit": the owner checked the labels (auto-new-level-digit-20261212-195503 frame 000020,
level 47; auto-new-level-digit-20261213-164329 frame 000001, level 48); `build-templates --levels-only` adds the digits,
refusing any that differs from one stored; both recordings are kept with the category `new-level-digit`. Test crops: the
status bar only (568x34, as the existing level-40 to level-43 fixtures), the name's line painted with level-40's empty one.

## Acceptance criteria

1. `level.json` holds 0 to 8; 0 to 6 are byte-for-byte as before.
2. The new tests read the two crops as 47 and 48 with every other value (windows set), and fail with the old `level.json`.
3. Over the ten auto-new-level-digit recordings, every frame whose level reads gives 47 or 48 as its label says, none other.
4. The Mac identity check (docs/recordings.md step 4): every built-in reader over the Mac's named recordings gives the same
   values and reasons frame by frame before and after, except levels that now read.
5. Both whole suites pass; check-rules 0; tcw validate 0 errors.
6. In play on Windows, the Progression Tracker counts EXP gained (qa by use).

## Risks

- A wrong label would teach a wrong digit. The owner checked both from enlarged badge pictures, and the existing 4 matches
  both badges' first digit exactly.
