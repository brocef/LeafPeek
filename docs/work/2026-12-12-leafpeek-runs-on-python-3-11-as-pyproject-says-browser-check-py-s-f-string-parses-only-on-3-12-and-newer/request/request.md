# LeafPeek runs on Python 3.11, as it says it does

## What and why

`pyproject.toml` says `requires-python = ">=3.11"` and the README says "Python 3.11 or newer", but no `leafpeek` command starts
on Python 3.11. `leafpeek/tools/browser_check.py` line 51 nests a quoted string inside an f-string with the same quote mark
(`f'{s.name} {... else ''}'`), which Python accepts only from 3.12 (PEP 701), and the command line imports that module at start.
So a player who follows the README with 3.11 gets a syntax error. Either the code must run on 3.11, or LeafPeek must stop
saying it does.

## Product changes

Either LeafPeek starts and passes its tests on Python 3.11, or the stated minimum becomes 3.12 (pyproject and README), so that
an install on 3.11 is refused by pip with a clear message instead of failing at the first command. *Assumption (no requester to
ask; found by a code review): keeping 3.11 is preferred, as the README and pyproject promise it and nothing in the code is
known to need 3.12 beyond this line.*

## Out of scope

Supporting Python older than 3.11. Changing the Python the README recommends installing (3.14).

## Constraints

- Whatever is chosen should stay true: a later change must not bring back 3.12-only code unnoticed.
- `ast.parse(..., feature_version=(3, 11))` on Python 3.14 does **not** reject this form (checked 2026-12-13), so a check must
  use something else, such as compiling the code with a real Python 3.11.
- The tests run on CPython 3.14 on both computers (the Mac and the Windows PC).

## References

- The code review of Windows part 2 (2026-12-12), which found it and fixed the same form in `tools/info.py`.
- `pyproject.toml` (`requires-python`) and README.md ("You need Python 3.11 or newer"): the promise in question.
- PEP 701 (Python 3.12): the f-string grammar change that makes this line valid only from 3.12.
- Asked; none provided beyond these (unattended run, 2026-12-13).
