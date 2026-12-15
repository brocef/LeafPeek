---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the orchestrating session, which did not write the change.

- **Owner's request covered:** AGENTS.md and README.md are registered, and so is every guide they name (CONTRIBUTING, design,
  displays, plugins, recordings, game-data, items, compatibility), each with its own trigger and a note on how to update it.
  `examples/` updates when the core Python API changes, and every example must still run afterwards. `tcw work docs` lists
  all 15 entries; `tcw validate` reports 0 errors.
- **Triggers:** the named Public-*-API triggers keep the Python API, the commands, the plugin interface and the host's
  protocol separate, so a change to one fires only its own entries. Project-defined triggers cover the rest.
- **Accepted decisions:**
  - No document was deleted; every file in docs/ is still linked.
  - The three findings documents are kept but not registered: they are dated evidence, and rewriting them later would
    falsify it.
  - Release notes are adopted. A developer changelog is not.
- **Worktree rule kept:** the implement stage's worktree rule is still in `.tcw/tcw-config.yaml` after the merge.
- **Tests:** the worktree's full run gave 3 failures, all caused by the shared editable install loading the main tree's
  code; filed as its own item (2026-12-15-tests-run-in-a-git-worktree-...). On main after the merge: test_rules.py,
  test_windows_fonts.py and test_capture_names.py give 169 passed, check-rules exits 0, and nothing under leafpeek/,
  tests/, tools/ or examples/ changed.
