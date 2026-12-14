# Implement, round 1 (Mac, 2026-12-14)

All plan steps are done on the Mac; the Windows run of step 6 is not (see below). The spec and plan were first changed by
the orchestrator's review decisions (comment 20261214T172121Z): goals 6, 8 and 9 dropped, an unresolved assignment
forgets a name an earlier assignment set, and every check resolves names the same way.

Only tests/test_os_boundary.py changed, besides this item's records.

## What was done, step by step

The tests for every step were written first, all at once, and run against the unchanged code; then the code of steps 1-5
was written. A scratch script (outside the repository) ran each `NEW_SITES` entry and each of the four other tests
separately, so each failure was seen on its own.

**Red before green, against the code before the change:**
- 17 of the 60 `NEW_SITES` entries failed, every new one but one (each returned an empty count). The one that passed,
  `from os import killpg` / `killpg = None` / `killpg(1, 9)` (`{"os.killpg": 2}`), pins that a name an import made is kept;
  before the change nothing was forgotten, so it passed. It went red when I made assignments forget every name (below).
- `test_every_form_of_a_start_is_found`, `test_every_form_of_a_console_event_is_found_and_words_are_not` and
  `test_the_picture_rule_finds_opencv_s_file_calls_however_imported_and_nothing_else` failed (the new alias cases).
- `test_what_is_not_system_specific_is_not_a_site` passed before the change, since the old code followed no assignment
  and found none of the new forms. So, after the change, I broke each behaviour it pins by replacing one method in a
  scratch script (the file itself was not edited), and each time it, or `test_every_form_of_a_new_site_is_found`, went red:
  - assignments never forget (no B1 fix): the not-a-site test fails, on the two-function `sep` example;
  - assignments forget names imports made too: the `killpg = None` entry fails;
  - the bare `__import__("os.path")` binds `os.path` instead of `os`: the `__import__("os.path")` entry fails;
  - every start method counted, `spawn` included: the not-a-site test fails.

### Step 1: one test for "is this a system module", and the rest of pywin32 (goal 7)

`_system_module(top)`: in `SYSTEM_MODULES`, or beginning `win32` or `_win32`; used in `_kind`, `visit_Import` and
`visit_ImportFrom`. `SYSTEM_MODULES` gains `winerror`, `servicemanager`, `winxpgui`, with the comment on the ordinary-word
modules left out. Two `NEW_SITES` entries.

### Step 2: importers and following assignments (goal 1, with B1's and B5's fixes)

- `_imported(node)`: the module an importer call (`__import__`, or a name in `IMPORTERS`) names by a constant;
  `visit_Call` notes it in place of its old inline code.
- `_stands_for(value)`: `_dotted`, or the imported module; for the bare `__import__` with no (or an empty) `fromlist`,
  the top-level name only (B5).
- `visit_Assign`: visits the right-hand side as before, then binds each plain-name target to what it stands for and
  remembers it in `assigned`; when the right-hand side resolves to nothing, a name in `assigned` is forgotten (B1).
  `visit_Import` and `visit_ImportFrom` take each name they bind out of `assigned`, so an import-made name is kept.
- `NEW_SITES`: `import_module("os")`, `s = signal`, `__import__("os.path")`, and the kept import name. Not-a-site:
  `p = os.path` / `p.join(...)`, and the two-function `sep` example.

### Step 3: every check resolves names the same way (B4)

- `_visit(finder, source)`: the imports first, then the whole file in order. `sites_in` uses it.
- `starts_in`, `picture_calls_in` and `console_events_in` are now `_Starts`, `_Pictures` and `_ConsoleEvents`, subclasses of
  `_Finder` run through `_visit`; their `ast.walk` loops are gone. Each keeps its old rules exactly (the picture and
  console checks still look at a name in any context, as before).
- New cases: `run = subprocess.run` / `run(['x'])` is `{"subprocess.run without timeout=": 1}` (and with `timeout=5`,
  nothing); `w = cv2.imwrite` / `w(p, x)` is `[2, 3]`; `k = os.kill` / `k(1, 0)` is `{"os.kill": 2}`.

### Step 4: separators and process settings as dictionary keys (goals 2 and 3)

`SYSTEM_NAMES` gains `os.altsep` and `os.path.altsep`; `SEPARATORS` holds the five separators; `visit_Compare`,
`visit_Dict` and `visit_Subscript` as planned. Five `NEW_SITES` entries and the separator, dictionary and plain-string
not-a-site cases.

### Step 5: asyncio's Windows parts and the start method (goals 4 and 5)

`_kind`'s asyncio rule also takes `ProactorEventLoop` and a second part of `windows_events` or `windows_utils`;
`visit_Import` notes `import asyncio.…`; `START_METHODS` and the check in `visit_Call`. Seven `NEW_SITES` entries and the
not-a-site cases, among them `set_start_method("spawn")` and `get_context(method="spawn")` (B7).

### Step 6: checks

See "Test result". `git diff --name-only` for this item lists only tests/test_os_boundary.py and this item's records.
The Windows run (`.venv\Scripts\pytest tests/test_os_boundary.py`) was not done: this was built on the Mac with no Windows
session at hand. The test reads only syntax trees, so no difference is expected; review should ask for it.

## Test result

Run just now from the worktree, on the Mac, with both items' changes:
- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`: **2925 passed, 46 skipped** in 13 min 25 s.
  The count matches the run before this change because every new case is an assertion inside an existing test.
- `.venv/bin/python -m pytest tests/test_os_boundary.py`: 15 passed. leafpeek/ outside platform/ reports no site,
  `ALLOWED` and `STARTS_ALLOWED` stay empty, and the scans of leafpeek/ (pictures) and tests/ (console events) stay clean.
- `PYTHONPATH=$PWD .venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- The spec's goal 1 forgot nothing on an unresolved assignment, which reported portable code (review finding B1); fixed
  before building.
- The spec's goals 6, 8 and 9 had no example in any code; dropped before building (B3).
- The plan put the dictionary-key site on the dictionary's first line (`node.lineno`); the code uses the key's own line,
  which is the same for a one-line dictionary and right for a dictionary written over several lines.
- The plan left `console_events_in` resolving names its own way. Decision B4 says every check resolves names the same way,
  so it follows assignments too (a choice I made; see below). The scan of tests/ stays clean.
- The plan's check-rules command (`.venv/bin/leafpeek`) runs the main checkout's code from a worktree; it was run with
  `PYTHONPATH=$PWD`.

## Records changed

None: the spec declares no capability or taxonomy change, and none was needed. Follow-up item filed:
leafpeek.work/2026-12-14-the-boundary-test-finds-system-specific-commands-run-outside-the-platform-layer (medium).

## Rejections answered

None: this is the first round. It answers the plan review recorded in comment 20261214T172121Z.

## Autonomous decisions

The orchestrator's decisions after the plan review (Codex: ACCEPT; the adversarial spec reviewer: NOT READY), applied to
the spec and plan before building:
- B1 (accepted, blocking): an unresolved assignment forgets a name an earlier assignment set; import-made names are kept;
  the two-function `sep` example is a must-report-nothing case.
- B3 (accepted): goals 6, 8 and 9 dropped; goals 1, 2, 3, 4, 5 and 7 kept.
- B4 (decided): every check resolves names the same way; `picture_calls_in` and `starts_in` follow assignments, with a
  test for each.
- B5 (accepted): a name assigned from the bare `__import__("os.path")` stands for `os` only.
- B6 (accepted): the dictionary-key form is cited from tests/plugins/escapes/main.py:34.
- B7 (accepted): `set_start_method("spawn")` and `get_context(method="spawn")` report nothing.
- B2 (separate): filed as the medium-priority item named above.

Mine, while building:
- `console_events_in` follows assignments too, as the fourth check that resolves names; decision B4 says every check.
- B5's rule applies only when `__import__` has no `fromlist` or an empty one, since with a non-empty `fromlist` it returns
  the named module itself.
- The dictionary-key site is on the key's line.
