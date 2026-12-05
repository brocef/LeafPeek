# Spec: cut recordings into key moments

Written after the code, which was made on the project owner's request before this item had a spec.

## Capability changes

- `tools/cut-recordings` (new, Supported).

## Problem

Recordings could only be kept or deleted as a whole.

## Goals

Keep the useful seconds of a recording at full quality, without using extra space, and know what each recording is for.

## Non-goals

Deleting by command, and noticing every kind of moment: `moments` lists map changes, level-ups, deaths and times without pictures.

## Design

`leafpeek recording moments`, `cut`, `describe` and `list` (`leafpeek/frames/cutting.py`, `leafpeek/tools/moments.py`). A part uses the same picture files under a second name, so it takes no extra space
and survives the deletion of the original. Categories and the steps to follow are in `docs/recordings.md`.

## Acceptance criteria

1. A part can be read after the recording it came from is deleted, and keeps its labels.
2. Its pictures take no extra space while the original exists.
3. An existing recording is never replaced, and a part without frames is refused.
4. `list` shows every recording by category, and a category can be changed.

## Risks

- On another disk the pictures are copied, and take space.
