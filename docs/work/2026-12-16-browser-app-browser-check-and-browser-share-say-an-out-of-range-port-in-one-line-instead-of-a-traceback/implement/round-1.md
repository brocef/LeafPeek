# Implement, round 1

Built on Windows by the Windows agent, 2026-12-16, on the branch `port-checks` from main 0030eb7d; final commit c0d18a41.
The orchestrator wrote this round from its report.

## What was done

Steps 1-6 as planned, one commit each (54afc2ee, 476b000a, e70f4293, 85b3b013, c4c106cd, c0d18a41), each test written first and
seen to fail:

- Step 1: `leafpeek/tools/ports.py`; `run` uses it, so a port in use at 65535 suggests 65534.
- Step 2: `QuietServer` binds as `_PageServer` did, which is removed. **Criterion 6 confirmed on Windows:** before this step a
  second `browser-check` or `browser-share` bound a port already in use without error ("DID NOT RAISE OSError"); after it, both
  refuse (5 runs of 5). The share restart test rebinds without `SO_REUSEADDR` (5 of 5), so the plan's stop condition did not arise.
- Steps 3-5: each tool says an out-of-range port (70000, 65536, -1) and a port in use in one line and starts nothing;
  `browser-app` binds before it makes or starts the host, and tests check that no `Host.start` ran and the data folder is untouched.
- Step 6: the release note under "Fixed".

## Departures from the plan

- `test_the_check_reads_from_a_kept_share_and_opens_no_port_of_its_own` spied on `browser_check.ThreadingHTTPServer`, which is gone
  there; the spy now watches `browser_check.QuietServer`, with the same meaning.
- The full suite ran after steps 2 and 6, with each step's own files and `test_cli_openblas.py` in between.
- `browser-app` keeps the host only once `host.start()` returns, so a host that failed to start is not stopped.

## Checks (Windows)

- Full suite: 4062 passed, 309 skipped, 2 failed. Both failures (`test_overlay_layout.py`, the two tests comparing reprs) fail on
  main 0030eb7d too: `without_addresses` matches lower-case hex only, and Windows prints addresses in capitals. Filed separately.
- `check-rules`: exit 0. `tcw validate`: 0 errors.
- QA scenario 2 by hand: with `browser-share` on 8772, a second share, `browser-check --port 8772` and `browser-app --port 8772` each
  exit 1 with one line on stderr, nothing on stdout, and open no browser.
