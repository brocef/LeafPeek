# Python 3.11

tools/browser_check.py:51 puts double quotes inside a double-quoted f-string, which parses only on Python 3.12 and newer. cli
imports that module, so no leafpeek command runs on 3.11, while pyproject says requires-python >=3.11 and the README says 3.11
works. Either fix the line (and add a check that the code parses on 3.11, for example ast.parse with feature_version=(3, 11)
over leafpeek/) or raise requires-python and the README to 3.12.

## Origin

Found by the code review of Windows part 2 (2026-12-12), which fixes the same form in tools/info.py on its branch.
