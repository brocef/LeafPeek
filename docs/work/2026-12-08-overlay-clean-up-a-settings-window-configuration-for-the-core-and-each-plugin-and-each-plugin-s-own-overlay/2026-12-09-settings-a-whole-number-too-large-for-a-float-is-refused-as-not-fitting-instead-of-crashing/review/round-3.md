---
verdict: accepted
judges: 3
---

# Review, round 3

Reviewed by the orchestrator. Round 3 is a 20-line fix to one function, `_too_long`, answering exactly the one
finding of review round 2. Round 2's reviewer had already checked everything else.

## Checks

- `_too_long` now remembers by id only dicts, lists and sets, and keeps a reference to each, so no id can be reused
  during the walk. A dict's names and values go straight into the walk. Tuples and frozensets are walked but not
  remembered; they cannot hold themselves except through one of the three that are.
- Review round 2's own probes (scratchpad hn-r2/p1.py, p2.py, p3.py), run again against round 3:
  - Every huge-number case is now refused with the plain message: a nested mapping (two forms), a deeper mapping, a
    list of mappings, a merge key, a list that holds itself, a set, an omap, negative hexadecimal, octal, base 60 and
    decimal with underscores.
  - The core's and a plugin's file both open with the defaults, and plugin.yaml declarations are left out with the
    plain message.
  - Two cases still load, rightly: `+0b` and 14001 ones is only 4215 decimal digits, and a huge decimal with `.0` reads
    as infinity, which `fit` refuses.
- test_settings.py and test_host_settings.py pass. The implementer's full run gave 1684 passed and 4 skipped.
  check-rules exit 0; `tcw validate` clean.
- The 12 new tests failed with round 2's code.

## Findings

None that belong to this change.

The implementer noted that after a file is refused, the next `File.set` rewrites it from the values in use, keeping
the refused file beside it as `<name>.broken-<time>.yaml`. That is the existing, documented behaviour for any file
that cannot be read, not a defect.
