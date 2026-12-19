# Plan

1. **`docs/capabilities/plugins/progression-tracker/tcw-capability.yaml`**: one sentence in `Gaps` about the last moments before Start or
   Resume. Done when it says what the spec's criterion 1 asks and the rest of the record is unchanged.
2. **`docs/design.md` 8.4**: one paragraph after the one about lines read exactly as in the last picture. Done when it says what criterion 2
   asks.

## Documentation Sync

- `docs/design.md`: step 2.
- No release note: nothing changes for a player. No other entry fires, since no code, command, event or setting changes.

## Verification

- `git diff` against the branch `exp-need` shows no file under `leafpeek/` (criterion 3), and `tcw validate` has no errors.
- Both texts are read against the spec's measurements by eye. No test reads either of them.
