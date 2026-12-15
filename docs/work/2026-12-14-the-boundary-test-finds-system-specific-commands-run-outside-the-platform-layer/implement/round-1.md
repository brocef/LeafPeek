# Implement round 1

## What was done, by plan step

1. **Comparison scripts** (scratchpad, not committed): `compare_boundary.py` runs origin/main's and this branch's
   `sites_in`, `starts_in`, `console_events_in` and `picture_calls_in` over every `.py` file in leafpeek/ (platform included)
   and tests/ and every source in both copies' `NEW_SITES`; `compare_rules.py` runs both copies of `rules.scan` over
   leafpeek/, examples/, tools/, tests/, the virtual environment's site-packages and the Python 3.14 standard library
   (leafpeek/tools/rules.py itself left out, since each copy skips only its own file). Before any change: no difference.
2. **Call-site commands** (tests/test_os_boundary.py): `COMMANDS`, `RUN_FUNCTIONS`, `COMMAND_KEYWORDS`, `_program`,
   `_Finder._command_word` and `_Finder._runs`; `visit_Call` adds `"<word> command"`. Tests written first and seen red
   (`test_every_form_of_a_new_site_is_found` failed on the first command entry).
3. **Commands held in a name**: `_stands_for` returns `command:<word>`; `_command_word` reads a name only through that value.
4. **The two comparisons**: `_texts` (a text constant, or the text items of a tuple, list or set) and
   `_start_method_read` in `visit_Compare`. `grep "def get_start_method"` over site-packages and the standard library finds
   only multiprocessing's own (context.py:204, 269), as the spec assumed.
5. Docstring of the boundary test: commands, and what slips past (a parameter, a function's result).
6. **check-rules** (leafpeek/tools/rules.py): `COMMAND_WORDS` (matched with `re.IGNORECASE`; `gps` added to
   `FORBIDDEN_NAMES`), `IMPORTED_PACKAGES` (`_IMPORT`, `_IMPORTER`), `COMMAND_ONLY` (`_COMMAND_ONLY`), and `find_names`
   ordering every match by its position. Tests in tests/test_rules.py written first and seen red (25 failed).
7. and 8. Records and documents: the check-rules capability description, rules.py's docstring, docs/design.md section 2's
   "How the rules are checked" and section 14's "Boundary test" line (its stale "one exception, the opener in desktop.py"
   replaced: `STARTS_ALLOWED` is empty), docs/plugins.md. README.md unchanged (already says functions, packages and commands).

After the spec review (below), also: a list's first item read whole, `program=`, the subscript rule limited to a dictionary
written at the call, the `d["ps"]` lookbehind, and the tests the reviewer asked for.

## Mutation check

Each rule broken by hand, one at a time, against its test file (scratchpad `mutate.py`):
- Boundary, 22 mutations (name value read and stored, `*x`, `+`, dictionary, subscript, f-string and its word-ending rule,
  `processes()` receiver and any receiver, `.exe`, capitals, path, quotation marks, keywords, `program=`, list item whole,
  subscript of anything, containers, the method form of `get_start_method`, `"spawn"` exclusion, `os.system`): all caught.
  The f-string word-ending rule was first missed; `f"open{suffix} x"` was added as a must-not-report case and then caught it.
- check-rules, 15 mutations (capitals for commands, capitals for everything, `;`/`:` statement starts, imports anywhere in a
  line, `from`, the importer, each of the three `ps` forms, the subscript lookbehind, the `ps` argument rule, `/bin/` paths,
  ordering, `gps`): 14 caught. One "missed": letting the module pattern start with `.`. It changes nothing, since a relative
  module's top part is empty and is never one of the four packages; there is no rule there to pin.

## Comparisons (run just now)

- Boundary: 448 files and sources, 1763 results the same, 29 added, **0 lost**. All 29 additions are this round's own
  `NEW_SITES` sources. No file in leafpeek/ (platform/ included) or tests/ gains or loses anything.
- check-rules, origin/main → this branch: leafpeek/ 0 → 0, examples/ 0 → 0, tools/ 0 → 0, tests/ 99 → 118 (all 19 added are
  example lines in tests/test_rules.py itself, not scanned by any test), site-packages 22 → 24 (Pygments: `get-process` in
  lexers/lisp.py:1882 and `gps` in lexers/shell.py:687, as the spec predicted), standard library 9 → 9. **None lost.**

## Test results (run just now)

- tests/test_os_boundary.py and tests/test_rules.py: 105 passed.
- Full suite (`PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`, with other builders running):
  3114 passed, 46 skipped, 3 failed. Two are timing tests under load (tests/test_minimap.py::test_speed,
  tests/test_shop_recording.py::test_one_frame_takes_less_than_50_ms); run again alone, both pass. The third,
  tests/test_tasks.py's check of tasks/shop-identical-pages.yaml, fails on origin/main too: that task names the market-analyzer
  item by its old top-level folder, which backlog commit 9222efc moved under its parent. Not this item's files.
- `tcw validate`: 0 errors, 0 warnings.
- `PYTHONPATH=$PWD .venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.

## What the plan or spec got wrong

- The spec's first version read a list's first item by its first word; a program path with spaces
  (`C:\Program Files\...\pwsh.exe`) would have been missed. The spec review caught it; the whole item is now the path.
- The spec's subscript rule (`d[k]` read as `d`) would have reported `command[1:]`. Limited to a dictionary written there.
- The spec said a name is read when "the same scope" assigned it; it is any scope the call can see (a module-level `command`
  read in a function), as every name in the test. The spec now says so.
- Criterion 3 forbade new results under the two widened kinds it asked for; corrected after the spec review.
- The `ps` list rule first matched `units["ps"]`; a lookbehind for `]`, `)` and word characters before `[` fixed it.

## Spec review

The adversarial spec reviewer (one round): READY WITH FIXES. Its findings and what was done with each are in the spec's
"Spec review" section. All accepted except two points on criterion wording, which the test sources themselves answer.

## Records changed

- docs/capabilities/tools/check-rules/description.md (declared `changed` in capabilities.yaml). No taxonomy change.

## Rejections answered

None: this is the first round.

## Autonomous decisions

- One item for all three merged requests, as the backlog merge set it up.
- Extra command words in `COMMANDS` beyond the request: `pwsh`, `rundll32`, `cscript`, `wscript`, `taskkill`, `launchctl`,
  `sw_vers`. Extra run functions: `getoutput`, `getstatusoutput`, `os.system`, `os.popen`, `asyncio.create_subprocess_exec`
  and `_shell`. Not `os.exec*`/`os.spawn*` (non-goal).
- A command held in a name is followed through the name table (`command:<word>`), so the scoping rules of the earlier item
  apply unchanged; a command passed through a parameter is not, so the 96aee2e incident itself would not have been caught
  (stated plainly in the spec).
- Lists and strings holding a command word anywhere are not reported (measured: the pointer's `"open"` state and similar
  ordinary uses in tests/).
- Any method named `get_start_method` counts; `== "spawn"`, `!= "spawn"` and `in ("spawn",)` are not sites.
- check-rules: `gps` matched in any capitals despite "GPS" being an ordinary abbreviation (measured: only Pygments);
  `gcim` and `gwmi` left out (their process query names `Win32_Process`, now matched in any capitals); `Win32_Process` is a
  command word because WMI queries ignore capitals; the `A`/`W` ending kept on command words; `ps` as the first item of a
  tuple left out (picosecond units measured in numpy and Pygments).

## Left for the owner

Nothing to record or capture. The Windows run of the two test files was not done (they read source text only).
