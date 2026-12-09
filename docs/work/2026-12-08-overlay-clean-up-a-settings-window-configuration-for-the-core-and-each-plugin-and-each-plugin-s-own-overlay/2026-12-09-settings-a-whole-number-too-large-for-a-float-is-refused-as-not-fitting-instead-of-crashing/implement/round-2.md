# Implement round 2: a whole number too long to write is refused, however it is spelled

Built on round 1's work, which was still uncommitted in the tree. Follows the plan's new section "Changes after review 1"
(steps 5 to 7) and the spec's new criterion 10.

## What was done

1. **Tests first.** Added to `tests/test_settings.py`:
   `test_a_declaration_holding_a_whole_number_too_long_to_write_is_left_out_plainly` (9 cases: a `number`'s default,
   minimum and maximum; an `integer`'s default with no limits, its maximum and its minimum; a type, a key and a
   description holding one), `test_a_setting_whose_name_is_a_whole_number_too_long_to_write_is_left_out_plainly`,
   `test_a_whole_number_too_long_to_write_makes_the_file_unreadable` (7 cases: hexadecimal, binary, octal, base 60 and
   decimal, in `integer` and `number` settings, in a list under a name that is not declared, and as a name) and
   `test_a_whole_number_too_long_to_write_while_running_keeps_the_values_it_had`. Added to `tests/test_host_settings.py`:
   `test_a_whole_number_too_long_to_write_in_the_core_s_file_does_not_stop_the_host` (hexadecimal `text_size`, binary
   `capture_delay`), `test_a_whole_number_too_long_to_write_in_the_core_s_file_while_running_keeps_the_values` (host
   started) and `test_a_plugin_s_setting_holding_a_whole_number_too_long_to_write_is_left_out` (a copied plugin's
   `plugin.yaml` with a huge `integer` maximum, a huge `integer` default and a huge `number` default).
   Run before the code: all 22 failed. How: the file and host tests with `ValueError: Exceeds the limit (4300 digits)
   for integer string conversion` (from `json.dumps` in `written`, or `_number` at `settings.py:47`) or with `parse`
   returning the values instead of `None`; the host-while-running test with "it did not happen" after "the host failed"
   was logged; the declaration tests with Python's text in the problem, the wrong message (`its maximum must be a
   number`, `it has no description`), or the setting kept; the name test with the `ValueError` raised inside
   `declarations`' own `except` handler (`settings.py:177`), which nothing caught.
2. **Step 5, `_too_long`** (`leafpeek/host/settings.py`): says whether a value holds, anywhere inside it, a whole number
   that `str()` refuses to write. Walks dictionaries (names and values), lists, tuples and sets without recursion, each
   container once (YAML can make a list that holds itself; checked, `a: &x [1, *x]` parses). The limit is Python's own,
   through `sys.get_int_max_str_digits()`, which also writes the number in the message.
3. **Step 6, `parse`**: refuses what it read when `_too_long` says so, with `it has a value that cannot be read (a whole
   number of more than 4300 digits)`. The decimal spelling, which PyYAML stops with Python's `ValueError`, is given the
   same words instead of Python's message.
4. **Step 7, declarations**: `_declaration` raises `it holds a whole number of more than 4300 digits` right after the
   entry is found to be a list of names and values, before any message writes a part of it; `declarations` checks the
   name first, since its own message writes the name.
5. **Documents**: spec Risks corrected and criterion 10 added; plan section "Changes after review 1"; `docs/plugins.md`
   (see below).

After the code all 128 tests in the two files passed.

## Test result

Run just now, after every change:

- `.venv/bin/pytest -q`: 1673 passed, 4 skipped in 339 s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- The spec's Risks said Python's 4300-digit limit stops any such number at `parse`. It stops only the decimal spelling.
  Corrected in the spec, as the orchestrator decided.
- A test case the plan section did not foresee: a whole number of more than 4300 digits as a plain YAML name is already
  a YAML mistake, because YAML allows a plain name of at most 1024 letters. The "as a name" case is written with YAML's
  `?` form, which has no such limit, so that the test reaches the new check rather than passing for the YAML reason.
- `declarations` itself crashed on such a name (its `except` handler writes the name), not only `_declaration`; the
  check had to be in `declarations`.
- `docs/plugins.md`: the brief named lines 70-85. The paragraph at line 71 was changed there; the "Declaring" rules
  sentence that says a broken declaration is left out sits at lines 90-91, a few lines below that range, and was changed
  too, to say a declaration holding such a number is one. No other agent was working on the file.

## Records changed

- None. `capabilities.yaml` declares no capability or taxonomy change; `host/settings` already promises that a value it
  cannot use is reported and never stops LeafPeek.

## Rejections answered

- `review/round-1.md` (rejected): the hexadecimal, binary, octal and base-60 spellings in a settings file, the
  `integer` setting (`capture_delay`) case, the `integer` setting with no limits, and the `plugin.yaml` limit and default
  cases, each by a test named above, as the "Orchestrator's decisions for implement round 2" section asks.
