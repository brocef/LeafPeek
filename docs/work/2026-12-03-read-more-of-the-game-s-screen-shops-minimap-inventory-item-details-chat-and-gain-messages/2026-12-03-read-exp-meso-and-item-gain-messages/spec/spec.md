# Spec: read EXP, meso and item gain messages

## Capability changes

- `helpers/gain-messages` (new, Partial): only at 1366 × 768, and only the messages seen so far.

## What the recording shows

Measured on `gameplay-2026-12-03` (847 frames).

- Up to 6 lines, 14 pixels apart. The newest is at the bottom and pushes the others up. All end at the same column, which moves with the status bar.
- The letters are Arial at 12 pixels, as names are, with no smoothing and a black shadow one pixel down and right. Lines are yellow or white.
- A line fades from full strength to nothing in 1 to 3 seconds. Lines fade at different speeds. The background can only make the ink brighter.
- The wording is fixed for EXP, party bonus and mesos.

## Design

- **Reader** (`leafpeek/builtin/gain_messages.py`): the value `gain_lines`, one entry per line, newest first. A fixed phrase is compared at the place where it must be, and each digit with all
  ten, with a clear margin. Item lines are read letter by letter and must match exactly.
- **Helper** (`gains`): works out how far the stack moved since the last observation, so that each message is counted once, also when the same text repeats. Events: `exp_received`, `mesos_gained`,
  `item_gained`.
- An item name must be read the same twice, because a bright background pixel can turn an "i" into an "l".
- `gain_lines` changes in nearly every frame, so a value can be marked as not announced: helpers see it, and no `value_changed` is sent.

## Acceptance criteria

1. On `gameplay-2026-12-03` the EXP messages add up to 4,679. The status bar gained 4,730; the other 51 came while an item's details covered the messages.
2. On made pictures, every phrase is read on dark, bright and noisy backgrounds at several strengths, and never wrongly.
3. The same message shown again is counted again. A line that stays is counted once. Lines already there at the start are not counted.
4. `gain_lines` gives no `value_changed` events, and the other events are the same as before on the recordings.
5. A frame of another size gives `unsupported_display_mode`.

## Risks

- **One place and one character's fights.** Other backgrounds, larger amounts and other messages may read differently. More recordings will show it.
