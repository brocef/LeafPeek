# Spec: read levels whose digits include 5 to 9

## Capability changes

- `reading/status-bar`: the level is read with the digits 0 to 5 (was 0 to 4).
- `tools/label-and-build`: a level digit can be added from labelled frames, also from a recording at double size,
  without rebuilding the other templates.

## Problem

`Level.read` (`leafpeek/builtin/status_bar.py` lines 162–167) matches each badge tile exactly against `level.json`, which
holds 0 to 4; any other digit gives `unreadable`. `ExpProgress` (`leafpeek/helpers/exp.py` lines 8–10, 31–41) counts EXP
only from accepted changes that include the level, so at level 45 EXP gained stays 0. `leafpeek build-templates`
(`leafpeek/tools/build_templates.py` lines 38–74) rebuilds every template from 1× frames only, and writes `level.json` from
just the frames given, so adding one digit would mean finding and passing every frame the templates came from.

The app's recording `auto-new-level-digit-20261206-003202` (74 frames, 2560 × 1440, Mac capture) shows 44, then 45 from
the level-up on. Halving its frames (every second pixel) gives the stored "4" exactly (checked on 10 frames), and the new
digit has one shape in all 57 frames that show it.

## Goals

1. `leafpeek build-templates --levels-only RECORDING:FRAME ...` adds the level digits shown in labelled frames to
   `level.json`, keeping every digit already there.
2. `level.json` gains the "5", from a frame of `auto-new-level-digit-20261206-003202` labelled level 45 and checked by the
   owner.

## Non-goals

Digits 6 to 9; any other template; the percentage-only EXP bar.

## Design

1. `--levels-only`: for each frame, its label must give `level` and be checked by a person (`checked_by`); otherwise the
   tool stops with a message naming the frame. A frame 1440 or more tall is halved (`pixels[::2, ::2]`) when the level
   badge's area is an exact double there (each 2 × 2 block one colour); a taller frame that is not is refused. The status
   bar is located as usual, the badge's tiles read with `level_tiles`, and their number must equal the label's digits. A
   digit already in `level.json` must have the same tiles, or the tool stops and writes nothing; new digits are added and
   the file written sorted. It prints which digits were added and which were confirmed.
2. The frame: `auto-new-level-digit-20261206-003202` frame `000073`, labelled `level: 45` (other values left out),
   `drafted_by` the agent, `checked_by` the owner after they confirm the badge by eye in chat.
3. The recording is kept whole with the category `new-level-digit` (docs/recordings.md), since a template was built from
   it.

## Acceptance criteria

1. Tests (generated pictures, a temporary templates folder): `--levels-only` adds a missing digit from a 1× frame and from
   a doubled one, keeps the others byte for byte, refuses a digit whose tiles differ from the stored one (writing nothing),
   refuses an unchecked label, and refuses a tall frame whose badge is not an exact double.
2. `level.json` has 0 to 5; "0" to "4" are unchanged (`git diff` shows only "5" added).
3. Test over the owner's data (skipped without it): every frame of `auto-new-level-digit-20261206-003202` whose badge shows
   two tiles reads level 44 before the level-up and 45 after it, with no frame unreadable for the level.
4. QA: `browser-app` through the kept browser share reads level 45, and EXP gained grows in the progression tracker while
   the owner plays; `leafpeek run` on the Mac shows the same.
5. `.venv/bin/pytest`, `leafpeek check-rules leafpeek/`, `tcw validate` pass.

## Risks

A wrong label would make a wrong digit permanent: the owner checks the label by eye, and the tool refuses any digit that
differs from one already stored.
