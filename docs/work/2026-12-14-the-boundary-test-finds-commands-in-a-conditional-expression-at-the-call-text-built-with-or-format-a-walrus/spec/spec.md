# Spec: the boundary test finds commands in a conditional expression, text built with % or .format, a :=, and a dictionary in a name

## Capability changes

None. Only `tests/test_os_boundary.py` changes.

## Decisions

- **D1. The four forms at the call**, read in `_Finder._command_word` as the forms it knows are:
  - `a if c else b`: either branch (the first that holds a command);
  - `"open %s" % p` and `"open {}".format(p)`: the text's first word, as plain text is read;
  - `(c := [...])`: what is assigned;
  - `d[k]` where `d` was assigned a dictionary with a command among its values. A name assigned a dictionary is marked
    apart (`HOLDS_COMMANDS_BY_KEY`), so that `command[1:]` or `d[1]` on a list held in a name is still not read: that runs
    what follows the program.
- **D2. A `:=` in a comprehension may assign** (the comment's suggestion). A comprehension may never run it (an empty
  iterable, a generator never consumed). Afterwards the name keeps the command it held if the new value is none, and takes the
  new value if that is a command. A name here holds one meaning, so it keeps the one more worth reporting: a command, then
  something known, then the new value. So both cases of the comment report `open`.
  - The not-a-site case `command = ["open"]; [(command := ["git"]) for _ in [0]]` is now a site. That list comprehension does
    run, but the finder does not tell a comprehension that runs from one that may not, and a false report here is safer than
    a miss. It moves from the not-a-site list to the sites.
- **D3. Everything else keeps its result.** Every other form in `NEW_SITES` and the not-a-site list gives what it gave, and
  `leafpeek/` outside `platform/` stays clean.

## Criteria

1. Each of the four forms is found, each with a case in `NEW_SITES`, and each was nothing on main.
2. Both cases of the comment, and the same with `for _ in []`, report `open`.
3. The text forms do not read a command that is not the first word (`"%s open" % tool`), nor a list's item (`d[1]`).
4. `tests/test_os_boundary.py` passes, the leafpeek/ check included.
