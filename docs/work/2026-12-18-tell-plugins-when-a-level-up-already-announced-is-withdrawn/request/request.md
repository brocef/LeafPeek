# Tell plugins when a level-up already announced is withdrawn

A level-up worked out from the EXP, while the level was not read, can turn out to be false. LeafPeek then goes back to the old level and takes the
counted EXP back, but the `level_up` event already sent stays. A plugin that counts level-ups has to notice by itself that a later `value_changed`
has a lower level.

**To decide:** whether plugins get an event of their own for this, for example `level_up_withdrawn`, which names the level-up it takes back.

- **For:** the correction is then part of the plugin interface, and no plugin has to repeat LeafPeek's own reasoning. At version 0.1 it is cheap to add.
- **Against:** every plugin that uses `level_up` has one more event to handle, and some actions, such as a notification, cannot be taken back.
- **Today:** nothing that ships with LeafPeek keeps a count from `level_up`, so no player sees a wrong number.

## Origin

The review of 2026-12-18-a-level-worked-out-from-the-exp-is-given-up-when-the-level-read-afterwards-contradicts-it-so-a-false-level, in the
autonomous run of 2026-12-18. Codex argued for the event. The orchestrator chose to document the present behaviour there and to leave the event to the
owner, because it adds to the plugin interface.

## References

- That item's implement/round-1.md: the three choices (a new event, an `estimated` field on `level_up`, or documentation only).
- docs/design.md, section 8.1: when `level_up` is sent.
