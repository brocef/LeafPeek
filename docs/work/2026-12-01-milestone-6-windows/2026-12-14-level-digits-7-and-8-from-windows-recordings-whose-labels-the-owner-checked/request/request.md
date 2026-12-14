# Level digits 7 and 8, from Windows recordings whose labels the owner checked

On 2026-12-14 the owner saw the Progression Tracker on Windows show no EXP gained. The level badge never read:
`leafpeek/builtin/templates/level.json` had the digits 0 to 6 only, and the character was level 47, then 48. Without the
level, `leafpeek/helpers/exp.py` accepts no EXP change (rightly: a level-up it cannot see would look like EXP lost).

LeafPeek recorded ten `auto-new-level-digit-*` recordings for this (docs/recordings.md, "A new level digit"). The badge is
the same artwork on Windows: the first digit matches the stored "4" pixel for pixel. The owner checked two labels in chat
on 2026-12-14, from enlarged pictures of the badge alone: auto-new-level-digit-20261212-195503 frame 000020 is level 47,
and auto-new-level-digit-20261213-164329 frame 000001 is level 48.

## Origin

The owner, in play on Windows, 2026-12-14.

## References

- docs/recordings.md, "A new level digit": the steps, including step 4, the Mac identity check.
- 2026-12-14-progression-tracker-says-why-it-counts-no-exp-when-the-level-is-not-read-instead-of-showing-0-gained: the
  related wording change.
