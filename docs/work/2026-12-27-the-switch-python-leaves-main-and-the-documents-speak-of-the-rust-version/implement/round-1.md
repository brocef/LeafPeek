# Implement, round 1

**Written on 31 December 2026, one day after the merge,** by an agent for the records that did not do the work. What was done is taken from the commits and comments; what is true today was looked up. The work is in `main` since d94293e47 (30 December). The records and the last mends are on the branch
`close-python-item`, in the worktree `.claude/worktrees/close-python-item`.

## What was done

The plan's table names each step with its commits. In short: 0f616a5f2 deleted the program, its tests, its tools and examples; 2bda96e70 and 09f7fae66 left one reader for the site and for web pages; 6f55ceb1d and 956ba3f06 changed the documents and records; 99d9aeb2e added the missing tests; b749c758e changed `AGENTS.md`.

**Mended on this branch,** lines in documents alone:

- `docs/design.md`: a paragraph at section 6 says that the blocks in Python in sections 6 to 8 are version 0.3's interface, and where the same stands in Rust. Five places named folders or a module that are gone (`leafpeek/helpers/` and `leafpeek.helpers`, `leafpeek/engine/`, the program in `leafpeek/host/`, `leafpeek.look`).
- `docs/for-developers.md`, "Getting it": what `git pull` does to a clone with 0.3, and the way back. Before, that stood in the spec alone.

## "Done when", today

| Point | Today | Shown by |
|---|---|---|
| Every Python file has a fate, and no tool needs Python | True | The spec's tables. No `.py` file outside `docs/work/`: `git ls-files '*.py' ':!docs/work'` is empty, and `rust/dev/tests/repository/python.rs` passes. A search of all code and configuration finds no call of Python by a tool. What remains is meant: LeafPeek starts a player's own plugin in Python, `check-rules` reads such files, and `rust/python/` is code in Rust |
| The books stay, and how a case is added is written | True | CONTRIBUTING.md, "Answer books" (lines 205 to 223). `cargo dev test --books`: 41 books, 0 failed |
| The documents and examples speak of the Rust version | True after the mends above | A search of every `.md` file outside `docs/work/`. Left as they are: release notes, findings, the review history, links to the tag, and pages that say themselves that an example is 0.3's (`docs/plugins.md`, `docs/displays.md`, design 12) |
| All tests pass on both computers without Python | True, by the numbers of others | Whole runs of 31 December, as the lead gave them: Mac 1,922 passed, 0 failed, 28 left out; Windows 1,891 passed, 0 failed, 26 left out. Run here: the repository's tests, 71 passed, and the books |
| The way back is written | True after the mend above | Tried in a clone with v0.3.0: the pull from GitHub removed `leafpeek/cli.py` and `pyproject.toml`, and `git checkout v0.3.0` brought both back |

## Tests, run now

- `cargo test -p leafpeek-dev --test repository`: 71 passed, 0 failed.
- `cargo dev test --books`: 41 books, 0 failed.
- `leafpeek check-rules .`: no forbidden names, exit 0. `tcw validate`: 0 errors.

Not run now: the whole suites, the site's tests, and anything on Windows.

## What the plan or spec got wrong

- The plan came after the work. The spec's order was not kept: see its section "Added 31 December 2026".
- **Criterion 3 was not met with 0.4.0:** neither its notes nor its README say what `git pull` will do.
- **Criterion 8 is met in part.** On the Mac the tag was set up today from `resources/python-packages-mac.txt` and the kept files, without the internet (with Python 3.14.6, where the list names 3.14.10): `leafpeek --version` says 0.3.0, and 384 tests of three files passed. The whole suite passed on that commit on 28 December, in the
  environment that was there already. Nobody set up the tag on Windows from its list.

## Records

Changed by the work: the seven capabilities and two terms in `capabilities.yaml`. Six of the capabilities and both terms changed in 6f55ceb1d, `tools/writes-stay-in-own-tree` in 87a825afc. **`capabilities-start.yaml` was written on 31 December, when the item was moved to this stage, so it holds them as they were after the change.**

No rejection is answered: there was none.
