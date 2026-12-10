# Implement, round 1

This is the first round, so it answers no rejection. It makes the seven edits of plan review 1 (the comment of
2026-12-10T21:56:42Z), recorded in both the spec and the plan under "Changes after plan review 1".

## What was done

1. **Clips (step 1, alone).** `leafpeek/frames/clips.py` gained `capture_to`, `record_to` and `stop_recording`, the task
   flag `_task` (cleared by `_finish` and by `_write`'s failure path, edit 1), and `_tell`, through which every answer goes
   so an error in it cannot stop a writer thread. `save` returns at once while a task recording runs. Twelve tests were
   added to `tests/test_clips.py` first. Run without the change, the seven that start no writer thread failed with
   `AttributeError: 'Clips' object has no attribute 'capture_to'` / `'record_to'` (`7 failed`). The three "refused while ..."
   tests start a moment recording before calling `record_to`; without the method they leave its writer thread waiting, and
   the first full run of the file hung on them, so they were not shown red on their own. With the change, all of
   `tests/test_clips.py`, `tests/test_keeping.py` and `tests/test_run.py` passed (`108 passed`), the old tests unchanged.
2. **The collector (step 2).** New `leafpeek/host/collecting.py` (`TASK`, `LONGEST`, `TaskCollector`) and
   `tests/test_collecting.py`, which failed to import before the module existed. It does not make `tasks/<id>/` (edit 7).
3. **The host (step 3).** `Manifest.collects`, which `read` never sets; `_Process` takes `tasks_folder` and `on_collect`;
   `Running._collect` and `_answer`; `Plugins` and `Host` take `collector`, and `Host` takes `development`. The new tests
   in `tests/test_plugins.py` (with the test plugin `tests/plugins/collector/`) and `tests/test_host.py` failed first
   (`6 failed`, `3 failed`). `tests/test_host_process.py` passes unchanged.
4. **`leafpeek run` (step 4).** `run.DEVELOPMENT`, `run.TASKS` and `_development`: `1` with the repository's `tasks/`
   folder turns development mode on (edit 5). Four new tests failed first (`4 failed, 16 passed`).
5. **The plugin (step 5).** `leafpeek/devtools/` with `development/plugin.yaml`, `tasks.py` and `main.py`, which sends
   `stop` at start (edit 2) and hides Previous and Next while busy (edit 4). `tests/test_development.py` failed to import
   first. `test_run.py`'s first new test now also checks `view()["plugins"]`.
6. **The repository's tasks (step 6).** `tests/test_tasks.py` passed at once, since the files were already written. With
   `shop-scrolling.yaml`'s `work` changed by hand it failed (`1 failed, 1 passed`); the file was then restored and is the
   same as before (`cmp`).
7. **Packaging (step 7).** `pyproject.toml` excludes `leafpeek.devtools*`. The wheel was built with the system Python
   (`python3 -m pip wheel ... --no-deps --no-build-isolation`) from a copy in
   `/private/tmp/claude-501/s/838861347434/scratchpad/dev-wheel/src`. It has 233 `leafpeek/` files, including
   `leafpeek/host/collecting.py`, and none under `devtools/`. Afterwards there was no `build/` or `dist/`, the existing
   `leafpeek.egg-info` was unchanged (checksums), and `.venv/bin/python -c "import leafpeek.devtools.development.tasks"`
   printed `import ok`.
8. **Documents (step 8).** docs/design.md (12.5, 14.2, 15), docs/plugins.md, docs/recordings.md ("Collection tasks"),
   README.md and AGENTS.md. The project declares no `work.documentation` and AGENTS.md has no Documentation Sync entries;
   its standing rules (design kept current, taxonomy and capabilities kept current) are what fired.

## Test result

Run just now: `.venv/bin/pytest -q` gave `1927 passed, 4 skipped in 332.49s`. `.venv/bin/leafpeek check-rules leafpeek/`
gave `No forbidden names found.` (exit 0). `tcw validate` gave `0 errors, 0 warnings, 0 unresolved`.

## What the plan or spec got wrong

- **`started` before the thread** (edit 3, as worded) would mean calling out of Clips while holding its lock, or starting
  the thread after releasing it, where `close` could join a thread not yet started. Instead, the writer thread tells
  `started` as its first act, which gives the same order. `record_to` also makes its `RecordingWriter` at once, under the
  lock, like `capture_to`.
- **`stop` naming a task.** The `stop` sent at start knows no task, so the collector checks `kind` first and `stop` needs no
  id. A `stop` that was taken has no answer of its own (the plan did not say).
- **The panel's shape.** A kit `Button` action takes no arguments, so `Panel` sends through `panel.send` and reads
  `panel.now`, rather than returning messages.
- **The wheel built in place** would rewrite the ignored `leafpeek.egg-info`; it was built from a copy.
- Not covered by the spec: a task recording that fails half-way keeps its folder with the pictures written so far, as moment
  recordings do; the panel counts it if it has a picture.

The spec and plan were changed to say all of this.

## Records changed

- New capability `leafpeek.capabilities/tools/development-tasks` (Supported; Gaps "Mac only (like leafpeek run)."; Subject
  `leafpeek.taxonomy/recording-and-replay`).
- New term `leafpeek.taxonomy/frame/recording/collection-task`, added to the vocabulary of
  `leafpeek.taxonomy/recording-and-replay`.
- No contradiction with `tools/overlay` or `apps/connect`: neither describes a plugin collecting pictures, and docs/plugins.md
  says the host ignores `collect` from other plugins.
