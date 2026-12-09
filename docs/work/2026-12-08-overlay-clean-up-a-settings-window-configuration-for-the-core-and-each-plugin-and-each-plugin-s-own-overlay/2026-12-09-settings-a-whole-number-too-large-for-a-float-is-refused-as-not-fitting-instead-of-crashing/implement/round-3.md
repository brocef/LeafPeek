# Implement round 3: a whole number too long to write is found inside a mapping too

Built on rounds 1 and 2, still uncommitted in the tree. Follows the plan's new section "Changes after review 2" (steps 8
and 9), as the "Orchestrator's decisions for implement round 3" in `review/round-2.md` ask.

## What was done

1. **Tests first.** Added 12 test cases, all failing with round 2's code:
   - `tests/test_settings.py`, `test_a_declaration_holding_a_whole_number_too_long_to_write_is_left_out_plainly`: a
     default `{b: N}`, `{x: {y: N}}` and `[{b: N}]` (N being the 4000-digit hexadecimal number). Failed with Python's
     "Exceeds the limit (4300 digits)" text in the problem instead of the plain words.
   - `tests/test_settings.py`, `test_a_whole_number_too_long_to_write_makes_the_file_unreadable`: `other: {b: N}`,
     `other: {x: {y: N}}`, `other: [{b: N}]`, and a merge key (`<<: *b`) inside `other`. Failed with `parse` returning
     the values and no reason.
   - `tests/test_host_settings.py`, `test_a_whole_number_too_long_to_write_in_the_core_s_file_does_not_stop_the_host`:
     the same four, in a core file that holds no declared setting, so the host writes the missing ones in at start.
     Failed with `ValueError: Exceeds the limit` from PyYAML's writer (`yaml/representer.py:165`).
   - `tests/test_host_settings.py`, `test_a_plugin_s_setting_holding_a_whole_number_too_long_to_write_is_left_out`:
     a fourth setting, `huge_mapping`, whose default is `{b: {c: N}}`. Failed with Python's text in its notice.
2. **Steps 8 and 9, `_too_long`** (`leafpeek/host/settings.py`): remembers by id only a dict, list or set, keeping each
   in `seen` (now a dictionary from id to the container) so its id cannot be reused during the walk; tuples and
   frozensets are still walked but not remembered. A dict's names and values go into the walk directly instead of its
   `.items()` pairs. The docstring says why.
3. **Plan**: section "Changes after review 2" added.

After the code, all 139 tests in the two files passed. The reviewer's probes
(`/private/tmp/claude-501/s/838861347434/scratchpad/hn-r2/p1.py`, `p2.py`, `p3.py`), run again: every huge-number case
is now refused (nested, deep, list of mappings, merge; `File.open` on both files; all three declarations). Two p1 cases
still parse, correctly: `+0b` with 14001 ones is a 4215-digit number, under the limit, and `1000…0.0` is a float that
YAML reads as infinity, which round 1 already handles.

## Test result

Run just now, after every change:

- `.venv/bin/pytest -q`: 1684 passed, 4 skipped in 317 s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- The plan's step 5 (round 2) said `_too_long` "visits each container once", and the code treated the short-lived
  `.items()` pairs as containers. That is what let ids be reused. Step 8 corrects it; nothing in the spec changes.
- Not a fault of this round, noted for the reviewer: after a file is refused, `File.set` still rewrites it from the
  values in use, the same for a huge number at the top level as nested (checked by hand). That is round 2's behavior for
  every unreadable file and was not changed.

## Records changed

- None. `capabilities.yaml` declares no capability or taxonomy change.

## Rejections answered

- `review/round-2.md` (rejected): ids reused for `.items()` pairs, so nested mappings were skipped; answered by steps 8
  and 9 and the tests named above, each shown failing first.
