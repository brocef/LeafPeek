# Plan: the colon-path test of the web page runs on Windows, and checks the colon there too

Built in the worktree `.claude/worktrees/colon-path` on branch `colon-path`, from `origin/main` at 25d8ecf4, on Windows.
Tests run with the plain command from the worktree (`..\..\..\.venv\Scripts\pytest`).

## Files

| File | Change |
|---|---|
| `tests/test_web_page.py` | `test_a_listed_path_with_a_colon_or_leading_out_through_a_link_is_never_served`: D1 and D2 |

No product file changes.

## Step 1: the test

**Changes** `tests/test_web_page.py`, in the test (`:572-590`):

- `(copy / "a:b.js").write_text("// a colon", encoding="utf-8")` moves into
  `try: ... except OSError: pass`, with a comment: on Windows `a:` names a drive, so the name is only listed; the server
  refuses it before reading.
- After it, `(copy / "colon.js:stream").write_text("// a stream", encoding="utf-8")`, with a comment: on Windows a hidden
  stream of `colon.js`, served without the colon check, since its real place is inside the app's folder.
- `listed = {**outputs, "a:b.js": "", "colon.js:stream": ""}`.
- The docstring says what each name checks on Windows.

**Done when:** `pytest tests/test_web_page.py` passes on Windows (criteria 1, 2).

## Step 2: the colon check, taken out once

In `leafpeek/host/web_page.py`'s `_plain`, remove `or ":" in path`; run the test by name on Windows. It fails, with
`colon.js:stream` answering 200. Put the code back (`git diff leafpeek` is empty) and copy the failure into the implement
round (criterion 3).

## Step 3: documentation sync (one block)

| Entry | Fires? | Why |
|---|---|---|
| `README.md` [Public-API], [Public-CLI-API], [Public-Engine-API]; `examples/` | no | No product change. |
| `examples/web_page.py`, `docs/displays.md` [Public-Display-API] | no | The server does not change. |
| `docs/plugins.md` [Public-Plugin-API] | no | No plugin change. |
| `docs/design.md` [Design-Decision] | no | No design decision. |
| `CONTRIBUTING.md` [Development-Workflow], `AGENTS.md` [Agent-Rules] | no | How tests are run does not change. |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Not touched. |
| `docs/compatibility.md` [Compatibility] | no | No reader's limit changes. |
| `docs/release-notes/upcoming/` [User-Visible] | no | Tests only. |

**Done when:** each row is checked, and nothing needs writing.

## Step 4: final checks

- `pytest tests/test_web_page.py` on Windows; `leafpeek check-rules leafpeek/`: exit 0; `tcw validate`: no errors
  (criterion 4). The full suite is not run on Windows until after the owner's two-computer test, as the orchestrator
  asked; the Mac runs it at review.

## Traceability

| Criterion | Step |
|---|---|
| 1 | 1 |
| 2 | 1 |
| 3 | 2 |
| 4 | 4 |

## Verification the tests cannot do

- **The Mac.** There both names are plain files; the reviewer's run shows the test still passes there.

## For the orchestrator

- **Skipped here, as agreed:** `tcw work advance` and `tcw work comment`. No blocker to record.
