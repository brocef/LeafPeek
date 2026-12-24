# Implement round 1

Branch `overlay-page`, in the worktree `.claude/worktrees/overlay-page`, on 2026-12-23, on top of `overlay-live`. **Steps 1a, 1b and 2 only.** Nothing was run on Windows. No browser and no overlay window was started on the Mac.

## What was done

| Step | Commit | |
|---|---|---|
| 1a, the package | `b0ea3327` | **a dependency, alone in its commit.** `websockets==17.4` in the extras `mac` and `windows` |
| 1b, the overlay's end of the connection | `eca4c5cb` | `leafpeek/host/page_link.py`, **which a person reviews**, and the examples of the proofs |
| 2, `leafpeek overlay --page` | `cb7bde80` | `leafpeek/tools/overlay.py`, `targets.py`, and the empty view in `placing.py` |
| Documents, the plan's gaps, this record | the commit after it | `docs/displays.md`, the README's command and list of files, `AGENTS.md` (with 1b) |

Steps 0 and 3 to 8 are open.

## Test results

On the Mac, just before this record was written, with the package in a folder of its own on `PYTHONPATH`, since it is not in the shared `.venv` yet:

- 1,113 Python tests near the change passed, 2 were skipped, and 1 failed. Not the whole suite.
- **The one that failed is not of this change:** `test_every_text_read_and_write_names_its_encoding` finds `text=True` in `tests/test_measure_browser_picture.py`, which came with `2072300c` of `overlay-live`.
- `check-rules` ended with 0, `tcw validate` found nothing.
- The 181 new tests ran five times more, each time without a failure.

**Seen failing:** most new tests passed at their first run, since the code was written beside them. So the code was then broken on purpose, one place at a time, and the tests were run each time: 56 places in `page_link.py`, 43 in `overlay.py`.
Seven of the first showed a test that was too weak, and those tests were sharpened until they failed. One place is left that no test notices: the package checks `Origin` a second time after we have.

**Without the package** `tests/test_page_link.py` is skipped as a whole, and 6 tests of `tests/test_overlay_page.py`. The run says so with `-rs`.

## What the plan or spec got wrong

- **Another number of the connection:** the plan did not say when the overlay may show its sentence. Before a proof, any program could have put it on the game. Both ends prove themselves first now, also with different numbers. The page's end must do so too.
- **The address with the code** had no form. It is `<page's address>/#/overlay/<code>`.
- **An overlay without a fitting secret** greets all the same, with a proof that nobody can make.
- **A code that became too old unused** had no notice. The one that names `--join` comes then.
- **A key that cannot be saved** had none either. The page does not join, the code stays, and the overlay says so.
- **While a code waits and an earlier page is there without a game,** the notice stays "Finish in your browser". That page's views are drawn.
- **What an old view said** would have stayed beside "says nothing": the host's notices and the plugins' problems. They go with the drawings. So does its `text_size`, which could have been said again each second.

## What Windows has to run

`tests/test_page_link.py` and `tests/test_overlay_page.py`, whole, with the package installed. Above all:

- `test_a_second_overlay_does_not_get_the_port`, `test_nor_does_an_overlay_get_the_port_of_another_program`, `test_no_other_program_gets_the_port_while_the_overlay_runs`, and
  `test_a_second_overlay_and_a_port_of_another_program_end_in_one_line` (`platform.bind_alone`);
- `test_a_page_that_reads_nothing_is_cut_off_and_holds_nothing_up` and `test_closing_sends_what_waits_and_gives_the_port_back` (whether a send that hangs ends when the connection is cut);
- the tests of the two files, which are renamed over an older one and deleted.

**By hand, with step 6:** that Windows opens a `file://` address of an `.html` file in the browser. No test does that.

## Records

None changed. The capabilities that `capabilities.yaml` declares belong to step 7, when a page takes part.
