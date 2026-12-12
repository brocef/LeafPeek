# Implement round 1

Answers no rejection: this is the first round. It carries out the seven edits of the plan review (comment
2026-12-12T16:02:55Z), made before coding: edits 1, 2 and 6 in request.md and spec.md, 3, 5 and 7 in plan.md, and 4 in the
plan's docs step (step 7) and then in the documents.

## The plan review's edits

1. **Font premise.** request.md ("Why") and spec.md (Problem, Decision 1's reason, Risks) now say that the reason that holds
   today is that each computer's results and `tasks/events.jsonl` are seen only by that computer's session, and that the font
   sets *may* differ (Wine against Windows smoothing and hinting; both look like Arial so far, not compared picture for
   picture). A new risk says the field is still worth having if the fonts turn out the same.
2. **Two risks added to the spec**: the `hello` is sent once while a frame stream's source is known only when its agent
   connects; and under a frame stream, where the pictures come from and where the results land differ. Both are left to the
   frame-stream item.
3. **The main.py wiring is tested.** The plan's step 2 gains `Panel.from_hello(folder, hello)` in tasks.py and its test; step 4
   makes main.py call it. Spec Decision 1 and criterion 9 name it.
4. **Docs.** The plan's step 7 gains recordings.md's `title` row and opening example, and design 12.5's "shows the collection
   tasks" sentence; all three were then written (below).
5. **`getattr`.** `TaskCollector.pictures_from` and `Running` read the value with `getattr(..., "pictures_from", None)`; the plan
   lists tests/test_host.py's `_Collector`, which needs no change because of it.
6. **Replay.** The spec now says `Replay` could know its source (the recording header's `platform`, recording.py:63) but stays
   "not known" in this change.
7. **The step 5 data test is dropped** from the plan.

## What was done, step by step

1. **The task file's `platform`.** tasks.py: `FIELDS` gains `platform`; `PLATFORMS`, `ONLY`; `Task.platform = "any"` as the last
   field; `heading` adds ", Mac only" / ", Windows only" inside the brackets; `load` checks it after the `kind` checks
   ("platform must be mac, windows or any"). Tests: `test_a_task_s_platform_is_read_and_any_by_default` (4 cases), five new
   cases in `test_a_wrong_task_file_is_reported_with_its_file_and_field`, a new `test_a_wrong_platform_names_the_three_it_may_be`
   (5 cases, the exact message), and three more headings in `test_the_heading_names_the_kind_and_amount`. 10 failed first. The
   five new cases of the existing parametrized test passed before the change, since "platform is not a field of a task" also
   starts with `tasks/x.yaml: platform `; that is why the exact-message test was added, and it failed first in all 5 cases.
   `test_a_task_file_loads_with_its_defaults` passes unchanged.
2. **The panel shows only the tasks that fit.** `Panel(folder, results, pictures_from=None)`: `every` holds all loaded tasks,
   `tasks` the ones that fit, `hidden` counts the others by computer; `counts` and the starting index are over `tasks`. Module
   function `pictures_from(message)` and class method `Panel.from_hello(folder, message)`. `rows` adds the `Not shown: N task(s)
   for Mac/Windows` rows and the "not known" row after the first row, and `No collection tasks for pictures from Windows.` (or
   `a Mac.`) when nothing fits. Six new tests (criteria 3, 4, 5, 6, 9 and the `from_hello` wiring): all 12 cases failed first,
   then passed; every existing panel test passes unchanged.
3. **The host tells the plugin.** `leafpeek.platform.here()`; `FrameInput.pictures_from = None`, `LocalCapture.pictures_from`
   gives `here()`, `Clips.pictures_from` gives its source's, `TaskCollector.pictures_from` its `Clips`' (with `getattr`);
   `_Process` gains `pictures_from` and adds it to the `hello` only inside the `tasks_folder` block and only for `mac` or
   `windows`; `Running` passes it. Tests: new tests/test_platform_here.py (2 tests), `test_the_pictures_come_from_the_computer_of_the_input`
   in tests/test_clips.py, `test_a_plugin_allowed_to_collect_is_told_where_the_pictures_come_from` in tests/test_plugins.py, and
   the three existing hello tests also assert `pictures_from` is absent (one of them now with a collector whose value is
   `"windows"` but no leave to collect). The new tests failed first (an `ImportError` for `here`, an `AttributeError`, a
   `KeyError`), then passed.
4. **The plugin.** main.py builds its panel with `Panel.from_hello(REPOSITORY / "tasks", message)`; the panel made before any
   `hello` stays without it. Covered by step 2's `from_hello` test and the existing real-process test.
5. **The two tasks.** `tasks/market-value-item.yaml` and `tasks/shop-scrolling.yaml` gain `platform: mac` after `kind`; both
   load with it (tests/test_tasks.py, unchanged; and `load` run by hand gives `(Capture x5, Mac only) Market-value item` and
   `(Recording x1, Mac only) Shop scrolling`). No test of their contents, per edit 7.
6. **Capability record.** `docs/capabilities/tools/development-tasks/description.md` gained the spec's sentence, before its last.
7. **Documentation Sync.** AGENTS.md and CLAUDE.md declare no Documentation Sync entries and the project no
   `work.documentation`; the standing rule "keep docs/design.md up to date" fired. docs/recordings.md: the opening paragraph
   (example heading with "Mac only", and what the panel lists and counts), the `title` row, the new `platform` row, the
   "makes the file wrong" paragraph, a sentence in step 1 on when to set `platform`, and "How it works inside" naming
   `pictures_from`. docs/design.md: 5.5 gains the sentence on each input's `pictures_from`; 12.5's "shows the collection tasks"
   gains "that fit where the game's pictures come from", and the `hello` sentence names `pictures_from` (decided 2026-12-12).
   `grep -n pictures_from` finds them in both files, and `grep -n '| \`platform\`'` finds the row (criterion 11).

## Test result (run just now)

- `.venv/bin/pytest -q`: 1996 passed, 4 skipped in 318.81s.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **`_Process`'s new argument would have shifted `on_collect`.** The plan put `pictures_from` after `tasks_folder`, but
  `Running` passes `tasks_folder` and then `on_collect` by position, so `on_collect` would have landed in `pictures_from`. It is
  the last argument instead, passed by name. Plan step 3 corrected.
- **tests/test_development.py's `FakeCollector` needs no change.** The plan said both fake collectors gain `pictures_from`; with
  `getattr` (edit 5) only tests/test_plugins.py's does, for its new test. Plan step 3 corrected with edit 5.
- **The wrong-value cases of the existing parametrized test could not fail first** (see step 1); an exact-message test was
  added for that, which the plan did not list.
- Not a plan error, a small choice: the `No collection tasks for pictures from ...` row is used only when nothing fits and
  something is hidden; a folder with no task at all still says `No collection tasks.` as before, as the plan said.

## Records changed

- Capabilities: `leafpeek.capabilities/tools/development-tasks` (description), as capabilities.yaml declares.
- Taxonomy: none, as declared.
- This item's request.md, spec.md and plan.md (the review's seven edits and the corrections above).

## Files

leafpeek/platform/__init__.py, leafpeek/engine/inputs.py, leafpeek/frames/clips.py, leafpeek/host/collecting.py,
leafpeek/host/plugins.py, leafpeek/devtools/development/tasks.py, leafpeek/devtools/development/main.py,
tasks/market-value-item.yaml, tasks/shop-scrolling.yaml, tests/test_platform_here.py, tests/test_clips.py,
tests/test_development.py, tests/test_plugins.py, docs/recordings.md, docs/design.md,
docs/capabilities/tools/development-tasks/description.md.

## Round 1 follow-up

Two notes from the code review, fixed:

- **`Panel` did not check `pictures_from`.** Given a value such as "linux", it hid the Mac and Windows tasks, and when nothing
  else was listed, `rows()` failed with a KeyError looking up the "No collection tasks for pictures from ..." row.
  `Panel.__init__` now treats any value other than "mac" or "windows" as not known, and that row looks up `FROM` without a
  fallback, since it is reached only when some task is hidden, which needs a known computer. New test
  `test_a_panel_given_a_computer_other_than_mac_or_windows_treats_it_as_not_known` in tests/test_development.py ("linux", an
  empty text and 5) failed before the fix and passes after.
- **docs/recordings.md, "Collection tasks"** said every task is listed "with a row saying so" when LeafPeek cannot tell where
  the pictures come from. The row appears only when at least one listed task is for one computer; the text now says that.
- Checks: `.venv/bin/pytest tests/test_development.py tests/test_tasks.py` 77 passed; `leafpeek check-rules leafpeek/` exit 0;
  `tcw validate` 0 errors, 0 warnings, 0 unresolved.
