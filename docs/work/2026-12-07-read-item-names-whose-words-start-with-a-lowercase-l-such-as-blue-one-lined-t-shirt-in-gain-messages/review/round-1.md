---
verdict: accepted
judges: 1
---

# Review, round 1

Reviewed by a separate read-only agent (tcw:reviewer), which did not write the code. It ran
`.venv/bin/pytest -q tests/test_gain_messages.py tests/test_gains.py` (116 passed), `tcw validate` (0 errors) and
`leafpeek check-rules leafpeek/` (exit 0), and its own check over the whole item table.

1. Whole names: **met**. 5149 names, 0 wrong, 0 unread; `with_capital_i` alone gets 2 wrong. The most l's in a name is 6.
2. Shortened forms: **met**. Counting each beginning once (46524), 0 wrong, 0 unread (447 wrong before). The spec's
   56904 counts a beginning once per name it begins; the spec and implement round now say so.
3. Made pictures of the five names: **met** (`test_a_name_whose_l_could_be_a_capital_i_is_read_as_the_table_has_it`).
4. Two readings give None: **met** (`test_a_name_the_table_has_with_either_letter_is_not_read`).
5. A name the table lacks keeps the guess: **met**.
6. Every existing test: **met**, from the full suite run in the implementing session (see below).

Questions the reviewer answered: `item_name` can give a name other than the one shown only when the shown name is not
in the table and an I/l variant of it is, which needs a missing item, no worse than before; matching the message
pattern on the text as read changes nothing outside the name (no l in "earned" or any category); a line dropped for
two readings behaves like any unreadable line in `gains.py` and is reported in `gain_unread`.

Findings, both belonging to this change and both fixed:
- The shortened-form counts did not say how they were counted. Fixed in the spec and implement round.
- `capabilities.yaml` declared gain-messages changed but its record was not edited. Added to its Gaps: a name the
  table has both with an I and with an l in the same place would not be read (none does today).

Separate changes: none.
