# Implement round 1

Branch `test-fixes`.

- Every reader's value type was read; no field holding another player's words goes unwithheld (spec, "What was checked
  first"). In particular, `Description` has no owner field.
- `tests/test_reading_privacy.py`:
  - `VALUES` sorts the 19 values the 7 built-in readers produce, and the fields of 13 dataclasses.
  - `test_every_value_of_every_built_in_reader_is_sorted`, `test_every_field_of_every_value_is_sorted` and
    `test_withheld_is_exactly_the_fields_sorted_as_another_player_s_words`.
- Seen failing:
  - with `WITHHELD` reduced to `title` only, the third test failed;
  - with a field `sender` added to `GainLine`, the second test failed ("not sorted").
  - Then all 3 passed.

## Test result

`tests/test_reading_privacy.py`: 3 passed. The full suite ran on the branch's last code commit (see the boundary item's round).

## Records changed

None.
