# The switch: plan

**This plan was written on 31 December 2026, after the work was merged.** Nobody worked from it. The work followed the spec's tables A, B and C ("The order of the steps"). Below is what was done, in order, so that a reader finds each part.

| | Step | Commits | What shows it |
|---|---|---|---|
| 1 | What only Python could answer is asked and written down; its packages are listed for each computer | up to ef5d91b0f, and the lists in `resources/` | `rust/books/tests-*.md`, `resources/python-packages-*.txt` |
| 2 | The tag `last-python` on ef5d91b0f | with the owner's yes, 29 December | `git ls-remote --tags origin` |
| 3 | The site and the web pages have one reader, the one in Rust | 2bda96e70, 09f7fae66 | The site's tests |
| 4 | The `.py` files, `pyproject.toml` and what only they read go | 0f616a5f2 | `rust/dev/tests/repository/python.rs` |
| 5 | The documents and the records | 6f55ceb1d, 956ba3f06 | A search for Python in the documents |
| 6 | The tests that were missing, and the watch over the player's files on Windows and Linux | 99d9aeb2e | `cargo dev test` |
| 7 | `AGENTS.md` and the agent's description | b749c758e, with the owner's yes of 30 December | The comment of that day |
| 8 | The merge into `main` | d94293e47, 30 December | `git log` |
| 9 | The last lines in documents that spoke of Python as if it ran still, and the way back for a clone | 31 December, on the branch `close-python-item` | The implement round |

## Documentation Sync

- `docs/design.md` [Design-Decision], `docs/plugins.md` [Public-Plugin-API], `docs/displays.md` [Public-Display-API], `docs/for-developers.md` [Building-On-LeafPeek], `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `docs/compatibility.md`, `CONTRIBUTING.md` and `AGENTS.md`: changed in steps 5, 7 and 9.
- `README.md` and a release note: no entry fires, since a player sees nothing of it.

## Verification

- The tag can be set up from its list, and the way back works in a clone. No test checks either, so both are tried by hand.
- Whether 0.3 still plays after the way back is not tried.
