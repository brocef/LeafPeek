# Spec: plugins on Windows keep the OpenBLAS thread limit, on purpose

## Capability changes

None. Plugins already get the limit today (see Problem); this item makes it a decision, tests it and documents it.

## Problem

- On Windows, NumPy's OpenBLAS reserves memory for each logical processor when NumPy is first imported. Measured on the
  Windows PC (16 logical processors), 2026-12-13: a Python that imports NumPy and multiplies two 300x300 matrices commits
  532 MB with 19 threads without `OPENBLAS_NUM_THREADS`, and 50 MB with 4 threads with it set to 1. The same with NumPy
  imported through `cv2`: 537 MB against 54 MB.
- `leafpeek run` sets `OPENBLAS_NUM_THREADS=1` unless the player already set it (`leafpeek/cli.py` `limit_threads`), and the
  host starts each plugin with a copy of its environment (`leafpeek/host/plugins.py:247`), so plugins inherit the limit
  today. Nothing tests that or says so.
- The plugin kit imports NumPy before a plugin's own code runs: `leafpeek/plugin.py` → `leafpeek.engine.subscriptions` →
  `leafpeek.engine.state` → `leafpeek/extend.py` (`import numpy`). So a plugin that sets the variable after
  `from leafpeek.plugin import ...` changes nothing.
- The other hosts that start plugins, `leafpeek browser-app` and `leafpeek host-process`, are not limited (`LIMITED` in
  cli.py). They read the game from a shared screen and run on another computer than the game's (docs/displays.md).

## Goals

1. Plugins started by `leafpeek run` get `OPENBLAS_NUM_THREADS=1`, unless the player set a value before starting LeafPeek, in
   which case they get the player's value. A test shows both, in the environment the host actually gives a plugin.
2. docs/plugins.md says so, and how a plugin gets more threads: set `os.environ["OPENBLAS_NUM_THREADS"]` before its first
   import of NumPy, of anything that imports it (such as `cv2`), or of anything from `leafpeek`; or limit or widen the pool
   while running with `threadpoolctl` (which the plugin installs itself). It says what that costs on the player's computer
   (about 30 MB per logical processor on Windows; nothing changes on a Mac, where NumPy uses Accelerate), and that OpenCV
   keeps its own thread pool, set with `cv2.setNumThreads`, which this variable does not control.
3. design.md section 12's sentence on OpenBLAS says plugins started by `leafpeek run` inherit the limit.

## Non-goals

- A manifest field for the thread count: a plugin can already set it itself (reviewed: more surface for no gain).
- Giving plugins NumPy's default (about 480 MB more per plugin on the game's computer on Windows).
- Making the plugin kit stop importing NumPy (it would let a plugin set the variable after importing `leafpeek.plugin`, and
  start faster). A possible later item; the documented order works today.
- Limiting `browser-app` and `host-process`: they run on another computer than the game's.
- OpenCV's and other libraries' thread pools.

## Design

- **Test** (tests/test_cli_openblas.py): start LeafPeek's host with a small test plugin that reports
  `os.environ.get("OPENBLAS_NUM_THREADS")`, after `limit_threads(["run"])` in a fresh Python, with the variable unset, and with
  it set to `4` beforehand. Expected: `"1"` and `"4"`. Run in a child Python, as the file's other tests are, so pytest's own
  environment is not changed. If starting a host in a child is heavy, the test may instead check the `env` the host passes
  (`plugins.py:247`) by building it the same way; the plan decides from the code.
- **docs/plugins.md**: a short section, "NumPy's threads", after "Writing one".
- **design.md section 12**: the sentence names plugins.

## Acceptance criteria

1. The test shows a plugin started by the host sees `1` when the variable was unset, and the player's `4` when it was set.
2. docs/plugins.md's section gives the opt-in (before which imports), threadpoolctl, the cost, the Mac, and `cv2.setNumThreads`.
3. design.md section 12 says plugins inherit the limit.
4. The suite passes; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports no errors.

## Risks

- A heavy third-party plugin runs slower on Windows until its author reads the guide. The guide's section is the answer.

## Autonomous decisions

- The decision (2026-12-13). Options: A keep the limit on purpose and document it; B give plugins NumPy's default; C a manifest
  field. lp-mac: A (the game's computer comes first; leave the variable set on the Mac too, for Intel Macs that get OpenBLAS;
  no C; mention cv2's pool; the test covers the player's value). The read-only subagent: A, measured that setting the variable
  before import works also through cv2, and found the plugin kit imports NumPy first, so the guide must say "before importing
  anything from leafpeek"; and asked to check every command that starts plugins. Chosen: A, with both sets of points.
- `browser-app` and `host-process` start plugins but aren't limited: left so, since they don't run beside the game.
