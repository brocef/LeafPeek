## Where the work is

Branch `2026-12-15-keep-docs-current-drop-what-is-no-longer-needed-and-declare-the-rest-as-tcw-documentation-entries`,
worktree `.claude/worktrees/` under the same name, rebased onto main at 3917f2e. The item's records were moved there
from main's docs/work.

## What was done

1. **Entries declared.** `.tcw/tcw-config.yaml` gained `work.documentation` under the existing `work:` key, beside the
   implement prompt entry, which is unchanged. There are fifteen entries (spec, "The entries"):
   - README.md three times: Public-API, Public-CLI-API and Public-Engine-API.
   - examples/ under Public-Engine-API, and examples/web_page.py under Public-Display-API.
   - docs/plugins.md under Public-Plugin-API, and docs/displays.md under Public-Display-API.
   - docs/design.md under Design-Decision.
   - CONTRIBUTING.md under Development-Workflow, and AGENTS.md under Agent-Rules.
   - docs/recordings.md under Recordings, docs/game-data.md under Game-Tables, and docs/items.md under Item-Pictures.
   - docs/compatibility.md under Compatibility.
   - docs/release-notes/upcoming/<folder>.md under User-Visible.

   Each project-defined or named trigger is defined in its entry's description.
2. **Release notes started.** I created `docs/release-notes/upcoming/README.md`. There is no `docs/changelogs/`
   folder, as the spec decides.
3. **CONTRIBUTING.md.** One addition under "How work is tracked", in "Its records": where the entries are declared,
   and that a change people will notice adds a release-notes entry.

No document was deleted. All ten docs/ files have living links (spec, "Which documents stay").

## Test results (run just now)

- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `tcw work docs` lists the fifteen entries.
- `.venv/bin/pytest -q` in the worktree: 3 failed, 3449 passed, 46 skipped. The three failures are:
  - `tests/test_rules.py::test_leafpeek_names_no_forbidden_function`
  - `tests/test_rules.py::test_command_exit_codes`
  - `tests/test_windows_fonts.py::test_every_template_file_is_packaged`

  They fail because of where the worktree sits, not because of this change. The shared `.venv` has an editable install
  of main's `leafpeek`, so the `leafpeek` command run in the worktree uses main's code. That code's checks of its own
  file paths then disagree with the worktree's paths. For example, `leafpeek check-rules leafpeek/` in the worktree
  flags `leafpeek/tools/rules.py`'s own list of forbidden names, while the same command on main exits 0.

  `git diff main -- leafpeek tests tools examples` is empty: this change touches no code. The orchestrator is to rerun
  those three tests on main after merging.
- An earlier run, before the rebase, also failed `tests/test_capture_names.py`. Main fixed that in 3917f2e.

## What the plan or spec got wrong

- **The owner widened the entries during implement.** The request's "Added" section records it. The new requirements
  were:
  - AGENTS.md gets a trigger of its own.
  - examples/ is covered.
  - The public surface is split into command line, Python package, plugin interface and display protocol.

  The spec's entries table, its criteria, and the plan's count went from eleven to fifteen to match. A new QA plan
  replaces the first one.
- **The plan did not foresee the worktree rule.** It assumed the main tree. The project added a rule to work in a
  worktree while this item was at plan, and this round followed that rule.
- **The plan did not foresee the editable install.** It assumed the whole suite passes in a worktree, which the
  editable install prevents for three tests (above).

## Records changed

- No taxonomy or capability records changed. `capabilities.yaml` is empty.

## Documentation Sync, over the whole change

- `Development-Workflow` fired for CONTRIBUTING.md, which is done.
- `Agent-Rules` did not fire. Agents receive the entries from TCW's stage prompts, and no rule or command changed.
- `User-Visible` did not fire, so this item adds no release-notes entry.
- No other trigger fired: no code, interface, decision, procedure, table or compatibility changed.

## Rejections answered

None. This is the first round.
