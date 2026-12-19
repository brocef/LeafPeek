# Plan

1. Dry run over today's captures and the debug pictures; list what is learned and what fits several ways.
2. Learn; compare every value with the old and the new letters.
3. Fixtures in `tests/fixtures/windows/bold12/`, and `tests/test_windows_bold12.py`.
4. Compare the descriptions that read with their pictures by eye; find out why names do not read.
5. **Documentation Sync**
   - `docs/compatibility.md`: the two Windows rows on equipment stats and the verdict on a scrolled item.
   - `docs/design.md`: the descriptions reader and the bold12 letters.
   - The gaps of both capabilities.
   - `docs/release-notes/upcoming/`: one note for players.
   - `tasks/win-bold12-equipment.yaml`: what is still wanted.
   - Not fired: `README.md`, `docs/recordings.md`, `docs/plugins.md` (no command, value or step changes).

## Verification

The related test files now. The full suite when the game is closed. `check-rules leafpeek/` and `tcw validate`.
