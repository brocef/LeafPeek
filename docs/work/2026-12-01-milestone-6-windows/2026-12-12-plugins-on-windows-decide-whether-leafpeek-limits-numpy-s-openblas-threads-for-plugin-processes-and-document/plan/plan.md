# Plan: plugins on Windows keep the OpenBLAS thread limit, on purpose

(Revised 2026-12-13 after review.)

## Step 1: browser-app limited

- tests/test_cli_openblas.py: `["browser-app"]` in the limited list; seen failing.
- leafpeek/cli.py: `LIMITED` gains `"browser-app"`; `limit_threads`' docstring names it.
- Done when: test_cli_openblas.py passes.

## Step 2: the plugin test

- A test plugin tests/plugins/threads/ whose `main.py` records, as its first lines, `os.environ.get("OPENBLAS_NUM_THREADS")`
  and `"numpy" in sys.modules`, then says hello through the kit and reports them (as tests/plugins/spills does).
- A test beside the spills/logs tests: `monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")`, start it through `Plugins`, read
  its report, assert `"1"` and `False`; stop in `finally` with bounded waits. It passes on its first run (the behaviour
  exists): drop the variable from plugins.py:247's environment once, see it fail, undo.
- Done when: it passes on Windows; the Mac session runs it too.

## Step 3: the documents

- docs/plugins.md, a section "NumPy's threads" after "Writing one" (goal 2's points).
- design.md section 12, the OpenBLAS sentence (goal 3).

## Documentation Sync

CLAUDE.md has no Documentation Sync section; the project declares no `work.documentation`. Documents touched: docs/plugins.md
and design.md section 12, as above. docs/displays.md: unchanged (it doesn't describe threads). No capability record changes.

## Verification

The QA plan's scenarios, on Windows with the game open.
