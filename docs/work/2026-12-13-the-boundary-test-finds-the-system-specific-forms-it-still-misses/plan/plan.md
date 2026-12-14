# Plan: the boundary test finds the system-specific forms it still misses

Spec: `../spec/spec.md`. Only tests/test_os_boundary.py changes (it already imports `from __future__ import annotations`).
Line numbers are as of 7f0ed00.

## Order with the check-rules item

The check-rules item (leafpeek.work/2026-12-13-check-rules-names-whole-packages-and-shell-commands-that-break-the-rules)
lands first; this item lands second, but does not wait for it. The check-rules item changes leafpeek/tools/rules.py,
tests/test_rules.py, docs/design.md section 2, docs/plugins.md, README.md and two record descriptions, none of which any step
here touches; this item changes only tests/test_os_boundary.py, which that item does not touch. The two can be built on
separate branches at the same time and merged in either order without a conflict, and step 6 checks it. No blocker is
recorded, and no combined review is needed, since no file is shared.

## Steps

Each step adds its `NEW_SITES` entries (and its not-a-site cases) together with the code that finds them, so the suite
passes after every step. All entries and results are those of the spec's acceptance criteria 1 and 2. Under the comment
line `# The check-rules item (...)` at line 212, the new entries go below a new comment line naming this item.

1. **One test for "is this a system module", and the rest of pywin32** (goal 7).
   - Add `_system_module(top: str) -> bool`: `top in SYSTEM_MODULES or top.startswith(("win32", "_win32"))`. Use it in
     place of the three `in SYSTEM_MODULES` tests: `_kind` (line 60), `visit_Import` (line 89), `visit_ImportFrom`
     (line 100).
   - `SYSTEM_MODULES` gains `"winerror"`, `"servicemanager"`, `"winxpgui"`, with a comment that pywin32's other modules
     begin `win32` or `_win32`, and its ordinary-word ones (`timer`, `odbc`, `dde`, …) are left out (spec non-goals).
   - `NEW_SITES` entries: the two pywin32 entries of criterion 1.
   - Done when: `.venv/bin/pytest tests/test_os_boundary.py` passes.

2. **Importers, a shadowed `__import__`, and `from os.path import *`** (goals 6, 8, 9).
   - `IMPORTERS` gains `"builtins.__import__"` and `"importlib.__import__"`. `STARRED` gains `"os.path"`.
   - Add `_imported(self, node) -> str | None` to `_Finder`: for a call of an importer (the bare `__import__` only when
     `self.own_import` is false, or a name in `IMPORTERS` through `_dotted`) whose first argument or `name=` is a text
     constant, that constant; otherwise None. `visit_Call` uses it in place of lines 127-131
     (`self._note(node, self._imported(node))`).
   - Add `self.own_import = False` to `__init__`, and a module-level `_binds_import(tree) -> bool`: true if the tree has a
     `def`, `async def` or `class` named `__import__`, an `ast.Name` `__import__` being stored, or an import alias whose
     local name is `__import__`. Set `finder.own_import = _binds_import(tree)` in `sites_in` before the first visit.
     (`starts_in`, `console_events_in` and `picture_calls_in` don't look at importers and stay as they are.)
   - `NEW_SITES`: the `builtins.__import__`, `importlib.__import__` and `from os.path import *` entries. Not-a-site cases:
     the two shadowed `__import__` forms of criterion 2.
   - Done when: the test file passes; the existing `__import__("json")` and `import_module(name)` cases still report nothing.

3. **Following assignments** (goal 1). Depends on step 2's `_imported`.
   - Add `visit_Assign(self, node)` to `_Finder`: first `self.generic_visit(node)` (so the right-hand side is noted as
     today), then `stands_for = self._dotted(node.value) or self._imported(node.value)`; when it is not None, for each target
     that is an `ast.Name`, `self.names[target.id] = stands_for`. Nothing else is followed (spec non-goals).
   - `NEW_SITES`: the `import_module("os")` and `s = signal` entries. Not-a-site case: `import os` / `p = os.path` /
     `p.join("a", "b")`.
   - Done when: the test file passes, and `test_system_specific_code_is_only_in_the_platform_layer_or_on_the_list` still
     passes (leafpeek/ outside platform/ stays clean: the spec's measurement says so; if it does not, stop and report the
     site rather than adding it to `ALLOWED`).

4. **Separators and process settings as dictionary keys** (goals 2 and 3).
   - `SYSTEM_NAMES` gains `"os.altsep"` and `"os.path.altsep"`. Add `SEPARATORS = {"os.sep", "os.pathsep", "os.linesep",
     "os.path.sep", "os.path.pathsep"}`.
   - Add `visit_Compare`: when any of `node.left` and `node.comparators` resolves through `_dotted` to a name in
     `SEPARATORS`, and any of them is an `ast.Constant` whose value is a `str`, add `(node.lineno, "separator comparison")`;
     then `self.generic_visit(node)`.
   - Add `visit_Dict`: for each key that is an `ast.Constant` whose value is in `KEYWORDS`, add
     `(node.lineno, f"{key.value}=")`; then `generic_visit`. Add `visit_Subscript`: when `node.slice` is such a constant,
     the same; then `generic_visit`.
   - `NEW_SITES`: the three separator entries and the two dictionary entries. Not-a-site cases: the separator, dictionary
     and plain-string forms of goal 10.
   - Done when: the test file passes.

5. **asyncio's Windows parts and the fork start method** (goals 4 and 5).
   - `_kind`, the asyncio rule (lines 70-71): also true when the last part is `ProactorEventLoop`, or the second part is
     `windows_events` or `windows_utils`.
   - `visit_Import`: also call `self._note(node, alias.name)` when the top-level name is `asyncio`, so
     `import asyncio.windows_events` is a site (`import asyncio` and `import asyncio.events` resolve to no kind).
   - Add `START_METHODS = {"multiprocessing.set_start_method", "multiprocessing.get_context"}`. In `visit_Call`: when
     `self._dotted(node.func)` is in it and the first argument or `method=` is a text constant other than `"spawn"`, add
     `(node.lineno, "start method other than spawn")`.
   - `NEW_SITES`: the four asyncio entries and the three start-method entries. Not-a-site cases:
     `asyncio.SelectorEventLoop()`, `import asyncio.events`, `get_context("spawn")` and `get_context()`.
   - Done when: the test file passes.

6. **Checks before committing** (criteria 3 and 4).
   - `.venv/bin/pytest` (whole suite) passes on the Mac; `tcw validate` reports no errors; `leafpeek check-rules leafpeek/`
     exits 0.
   - `git diff --name-only` lists only tests/test_os_boundary.py and this item's own records.
   - On the Windows PC (the peer session, or whoever has it): `.venv\Scripts\pytest tests/test_os_boundary.py` passes. The
     test reads syntax only, so this is expected to match the Mac; record the result in the implement round.

## Documentation Sync

None fires. The project's agent guide has no documentation entries (`tcw work docs`: none declared), and the rule "keep
docs/design.md up to date when a decision changes" is not triggered: design.md's "Boundary test" line (1797) describes the
test's purpose, not its list of forms, and stays true. The test's own docstring already says it is an early warning that a
name built at run time slips past; it needs no change. No capability or taxonomy record changes.

## Verification (what the tests cannot check)

- That the forms chosen are the realistic ones: a judgment, recorded in the spec with its measurements. Nothing to run.
- The Windows run of step 6, if no Windows computer is available when this is built: say so in the implement round, and
  the review asks for it.
