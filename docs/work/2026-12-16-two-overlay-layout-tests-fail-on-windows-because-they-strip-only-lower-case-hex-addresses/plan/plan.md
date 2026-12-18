# Plan: the overlay layout tests strip a function's address in either case

Built in a worktree under `.claude/worktrees/` on a branch of its own, from `origin/main`, on Windows (where the two tests
fail). Tests run with the plain command from the worktree (`..\..\..\.venv\Scripts\pytest`).

## Files

| File | Change |
|---|---|
| `tests/test_overlay_layout.py` | `without_addresses`'s pattern (D1), and one new test (D2) |

No product file changes.

## Step 1: the helper's test, seen to fail

**Changes** `tests/test_overlay_layout.py`: after `without_addresses` (`:1703-1705`), add
`test_an_address_is_taken_out_whatever_the_case_of_its_letters`. It defines a small class `Written` whose `__init__` keeps
a text and whose `__repr__` returns it, and asserts:

```python
assert without_addresses([Written("<function f at 0x7f3a2b1c>"), Written("<function g.<locals>.h at 0x000001E4282B3A00>")]) \
    == "[<function>, <function>]"
```

**Done when:** run by name, it fails with today's pattern (the upper-case address stays in), on any system. Copy the
failure into the implement round. Not committed alone: step 2 follows in the same commit.

## Step 2: the pattern

**Changes** `tests/test_overlay_layout.py:1705`: `0x[0-9a-f]+` becomes `0x[0-9A-Fa-f]+`. The docstring is unchanged.

**Done when:**

- the new test passes (criterion 2);
- `pytest tests/test_overlay_layout.py -k "wrapped_row_that_fits or every_line_shown_draws_as_today"` gives 2 passed, and
  again in each of 5 runs in a row (criterion 1);
- the whole of `tests/test_overlay_layout.py` passes (criterion 3).

Commit steps 1 and 2 together.

## Step 3: documentation sync (one block)

| Entry | Fires? | Why |
|---|---|---|
| `README.md` [Public-API], [Public-CLI-API], [Public-Engine-API]; `examples/` | no | No product change. |
| `examples/web_page.py`, `docs/displays.md` [Public-Display-API] | no | No display or host change. |
| `docs/plugins.md` [Public-Plugin-API] | no | No plugin change. |
| `docs/design.md` [Design-Decision] | no | No design decision. |
| `CONTRIBUTING.md` [Development-Workflow] | no | How tests are run does not change. |
| `AGENTS.md` [Agent-Rules] | no | No rule for agents changes. |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Not touched. |
| `docs/compatibility.md` [Compatibility] | no | No system, picture source or reader limit changes; a test that was failing on Windows is not a reader's limit. |
| `docs/release-notes/upcoming/` [User-Visible] | no | Tests only. |

**Done when:** each row is checked, and nothing needs writing.

## Step 4: final checks

- The full suite on Windows. Any failure already on `origin/main` is named in the implement round, with its test id.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: no errors (criterion 5).

## Traceability

| Criterion | Step |
|---|---|
| 1 | 2 |
| 2 | 1, 2 |
| 3 | 2 |
| 4 | 4 |
| 5 | 4 |

## Verification the tests cannot do

- **On the Mac.** The new test checks both cases there too. The two drawing tests' Mac run is the reviewer's.

## For the orchestrator

- **Skipped here, as agreed:** `tcw work comment` (the QA plan, in my report) and `tcw work advance`. No blocker to record.
