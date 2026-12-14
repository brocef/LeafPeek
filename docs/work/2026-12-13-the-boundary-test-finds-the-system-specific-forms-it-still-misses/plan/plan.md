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

2. **Importers and following assignments** (goal 1, with B1's and B5's fixes).
   - Add `_imported(self, node) -> str | None` to `_Finder`: for a call of an importer (the bare `__import__`, or a name in
     `IMPORTERS` through `_dotted`) whose first argument or `name=` is a text constant, that constant; otherwise None.
     `visit_Call` uses it in place of lines 127-131 (`self._note(node, self._imported(node))`).
   - Add `_stands_for(self, value) -> str | None`: `self._dotted(value)`, or for an importer call the imported name; for
     the bare `__import__` without a `fromlist`, only its top-level part (B5).
   - Add `self.assigned: set[str]` to `__init__`, and `visit_Assign(self, node)`: first `self.generic_visit(node)` (so the
     right-hand side is noted as today), then for each target that is an `ast.Name`: when `_stands_for` gives a name,
     `self.names[target.id] = it` and add the target to `assigned`; when it gives None and the target is in `assigned`,
     remove it from both (B1). `visit_Import` and `visit_ImportFrom` remove each name they bind from `assigned`, so a name
     an import made is never forgotten. Nothing else is followed (spec non-goals).
   - `NEW_SITES`: the `import_module("os")`, `s = signal` and `__import__("os.path")` entries. Not-a-site cases:
     `import os` / `p = os.path` / `p.join("a", "b")`, and the two-function `sep` example.
   - Done when: the test file passes, and `test_system_specific_code_is_only_in_the_platform_layer_or_on_the_list` still
     passes (leafpeek/ outside platform/ stays clean: the spec's measurement says so; if it does not, stop and report the
     site rather than adding it to `ALLOWED`).

3. **Every check resolves names the same way** (goal 1, B4).
   - Add `_visit(finder, source)`: parse, visit every `Import`/`ImportFrom` first (as `sites_in` does today), clear what
     that first pass found, then `finder.visit(tree)`. `sites_in` uses it.
   - `starts_in`, `picture_calls_in` and `console_events_in` become `_Finder` subclasses (`_Starts`, `_Pictures`,
     `_ConsoleEvents`) whose `found` set the visit fills, each run through `_visit`; their `ast.walk` loops go.
   - New cases: `run = subprocess.run` / `run(["x"])` for `starts_in`; `w = cv2.imwrite` / `w(p, x)` for
     `picture_calls_in`; `k = os.kill` / `k(1, 0)` for `console_events_in`. Each written first and seen to fail.
   - Done when: the test file passes, every existing case of the three checks keeps its result, and the scans of leafpeek/
     and tests/ stay clean.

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
     `asyncio.SelectorEventLoop()`, `import asyncio.events`, `get_context("spawn")`, `get_context(method="spawn")`,
     `set_start_method("spawn")` and `get_context()`.
   - Done when: the test file passes.

6. **Checks before committing** (criteria 3 and 4).
   - `.venv/bin/pytest` (whole suite) passes on the Mac; `tcw validate` reports no errors; `leafpeek check-rules leafpeek/`
     exits 0.
   - `git diff --name-only` lists only tests/test_os_boundary.py and this item's own records.
   - On the Windows PC (the peer session, or whoever has it): `.venv\Scripts\pytest tests/test_os_boundary.py` passes. The
     test reads syntax only, so this is expected to match the Mac; record the result in the implement round.

7. **After code review round 1: scoped names** (review/round-1.md, decisions 1 to 4).
   - `_Finder` gains scopes: `visit_FunctionDef` (and the async one), `visit_Lambda`, `visit_ClassDef` and the four
     comprehensions each visit their body from a copy of the names around them, with parameters forgotten and the scope's
     own imports read first (`_own_imports`, which does not look inside a nested function or class), and put the names back
     afterwards. Defaults, decorators, annotations and base classes are visited in the scope around. A `def` or `class`
     forgets an assigned name of the same name in the scope around.
   - One rule for every binding (`_bind`): a name an import made is kept; otherwise a resolved value makes an alias and an
     unresolved one forgets it. `visit_Assign`, `visit_AnnAssign` (with a value), `visit_For`, comprehension variables and
     tuple targets (each name given something unresolved) go through it. `_visit` reads only the module's own imports
     first; each scope reads its own as the visit enters it.
   - Tests: the reviewer's must-report cases in `NEW_SITES` and the start, console-event and picture tests; its
     must-report-nothing cases in the not-a-site test, against a module-level `sep` so each form must forget it by itself;
     one `NEW_SITES` entry for each of the five unpinned rules. Each entry is checked to fail when its rule is broken.
   - Done when: the file passes; a comparison with origin/main's copy over the reviewer's cases, this file's own cases and
     every file in leafpeek/ and tests/ finds nothing origin/main found and the new copy does not, outside the decided
     exception (an import inside a function is local to it).
8. **Review round 2's fixes** (review/round-2.md, decisions 1 to 3).
   - `_Finder` keeps `around_class` while it visits a class body: the names around the class and the names the class
     body's own imports bind. A function written in the class body starts from those names plus the class body's
     import-made ones, not from the class body's names. `visit_withitem`, `visit_ExceptHandler`, `visit_MatchAs`,
     `visit_MatchStar` and `visit_MatchMapping` give the names they bind something unresolved; `visit_NamedExpr` binds as
     an assignment. `_visit` also reads first the imports a function makes of a name it declares `global`.
   - Tests: a sites and a starts case for methods; must-report-nothing cases for each new binding form against a
     module-level `sep = os.sep`; one `NEW_SITES` entry each for the class body as a scope, a comprehension variable not
     leaking, function defaults being visited, a class body's import used in a method, and a `global` import. Each is
     checked to fail when its rule is broken.
   - Done when: the file passes, and the comparison of step 7, with the reviewer's round-2 probe cases, again finds
     nothing origin/main found and the new copy does not, outside the decided exception.

## Documentation Sync

None fires. The project's agent guide has no documentation entries (`tcw work docs`: none declared), and the rule "keep
docs/design.md up to date when a decision changes" is not triggered: design.md's "Boundary test" line (1797) describes the
test's purpose, not its list of forms, and stays true. The test's own docstring already says it is an early warning that a
name built at run time slips past; it needs no change. No capability or taxonomy record changes.

## Verification (what the tests cannot check)

- That the forms chosen are the realistic ones: a judgment, recorded in the spec with its measurements. Nothing to run.
- The Windows run of step 6, if no Windows computer is available when this is built: say so in the implement round, and
  the review asks for it.
