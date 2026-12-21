# Plan: follow the stack of gain messages by how fast its lines fade

1. **Tests first,** in `tests/test_gains.py`, one for each of the spec's criteria 5 to 11, with made lines. They are run against the old code before step 2.
   The tests for what must *not* change (criteria 8 and 9) pass on the old code; each is seen failing when its part of the rule is broken.
2. **The helper,** `leafpeek/helpers/gains.py`:
   - `FASTEST` becomes 1.3.
   - New named constants, each with what it was measured on: `BRIGHTER` (0.06), `HARDLY` (a fifth), `STILL` (1.8), and for the fading speed its start,
     its least value and the 1.5 that makes a new line likely.
   - `_moved` gets the fading speed and gives back the number of new lines and the speed to keep. `Gains` holds the speed and forgets it in `_start`.
   - Proof: the new tests and all existing tests of the helper pass.
3. **Documentation Sync**
   - `docs/design.md`, section 8.4: how the stack is followed, and why.
   - `docs/capabilities/helpers/gain-messages/tcw-capability.yaml`: its gaps, with the item at implement.
   - `docs/release-notes/upcoming/<folder>.md`: one note for players.
   - `docs/compatibility.md`: looked at; changed only if it states this limit.
   - No other entry fires: no name, command, setting or event changes.

## Verification

- **Criteria 1 to 4:** all recorded pictures followed with the real code, not with the copy used for the spec, and compared with it event by event.
- **Broken on purpose,** in copies outside the repository, one part at a time. Tests must fail each time.
- **Lines that never look strong:** the strongest new line in each sharp recording and each browser set, as the orchestrator asked.
- The test files the orchestrator named, `check-rules leafpeek/` and `tcw validate`, in one process. The orchestrator runs the full suite.
