# Plan: an item whose name the tables have is counted when it is read once, after three checks on the reading

1. **Tests first,** each seen failing before steps 2 and 3, for both font sets.
   - `tests/test_gain_checks.py` (new): the reader on drawn lines. A lit digit and a lit letter (criteria 8 and 9), a name that lost its
     beginning (6), a shortened name that lost its beginning (7), and the right lines beside each that must still be read.
   - `tests/test_gains_names.py`: the helper. A known name read once (4), an unknown name (5), and a reading missing in one picture (10).
   - `tests/test_gains.py` and `tests/test_gains_names.py`: the tests that state the old rule are changed to the new one. The round names
     them.
2. **The reader,** `leafpeek/builtin/gain_messages.py`: the three checks, used by `_item` for a name that the tables have, after
   `_put_right`. A line that fails one is not read. `_item_drawn` is not touched. After this step every test of the helper still passes,
   as fewer wrong names reach it.
3. **The helper,** `leafpeek/helpers/gains.py`: a known name is told at its first reading, an unknown one after two equal readings at
   every strength. `SURE` goes. This is the riskiest step, so it comes after the checks.
4. **Documentation Sync**
   - `docs/design.md`, section 8.4: the rule, the checks, the times, and the text on Pause.
   - `docs/capabilities/helpers/gain-messages`: its gaps, once the item is at implement.
   - `docs/release-notes/upcoming/<folder>.md`: one note for players.
   - Comments in `leafpeek/plugins/progression_tracker/` that speak of two readings, if there are any.
   - Looked at, and changed only if they state the old rule: `README.md`, `docs/plugins.md`, `docs/compatibility.md`.

## Verification

- **Criteria 1 to 3:** every recorded picture read and followed with the code before and after, also as a browser would send it.
- **The 37 wrong names** drawn again with the final code, and a second set with another random start. Any wrong known name that still gets
  through is reported.
- **Broken on purpose,** in a copy outside the repository, one at a time: each of the three checks left out, and the helper believing an
  unknown name at once. Tests must fail each time.
- **The times of design section 8.4:** how soon an item is told, and an item read once before Pause and again after it.
- **Cost:** the two versions in turns, smallest of six runs each, with nothing else of mine running. Over 5 %, the orchestrator is told
  before anything is tuned.
- The test files the orchestrator named, `check-rules leafpeek/` and `tcw validate`, in one process. The orchestrator runs the full suite.
