# Implement round 1

Branch `test-fixes`, commit 3025fc3e, from main 44868084.

## What was done

- `tests/test_os_boundary.py`, `_Finder._command_word` reads (D1):
  - `IfExp`: either branch;
  - `%` with text on its left, and `.format` called on text: the text's first word;
  - `NamedExpr`: what is assigned;
  - `Subscript` of a name holding a dictionary. `_stands_for` marks a name assigned a dictionary with
    `HOLDS_COMMANDS_BY_KEY`, so a list held in a name and subscripted (`d[1]`, `command[1:]`) is still not read. A name with
    either mark used whole is read as before.
- `_in_scope`: a comprehension's `:=` goes through the new `_may_bind` (D2). Afterwards the name takes the new value if it
  is a command, keeps a command it held, keeps what it stood for when the new value is unresolved, and otherwise takes the new
  value, as before.
- Cases:
  - `NEW_SITES`: the four forms, with the conditional's command in each branch. The comment's two cases are added, plus the
    second with `for _ in []`. Also the old not-a-site case `command = ["open"]; [(command := ["git"]) for _ in [0]]`, moved
    there (D2).
  - The not-a-site list: `"git %s"`, `"git {}".format`, `"%s open" % tool`, a list's `d[1]`, and a `:=` of `git` in a
    conditional.
- Seen against main's finder: every added site gave nothing, except the first comment case (a generator that may assign
  `open`), which main already reported and still does.

## Test result

On the Windows PC, the full suite on 3025fc3e (`.venv\Scripts\pytest -q`) passed: 4738 passed, 310 skipped, in 986 s. It
includes `test_system_specific_code_is_only_in_the_platform_layer_or_on_the_list`, so `leafpeek/` outside `platform/` is
still clean. `tests/test_os_boundary.py`: 16 passed. `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors,
0 warnings.

## What the plan or spec got wrong

Nothing.

## Records changed

None.
