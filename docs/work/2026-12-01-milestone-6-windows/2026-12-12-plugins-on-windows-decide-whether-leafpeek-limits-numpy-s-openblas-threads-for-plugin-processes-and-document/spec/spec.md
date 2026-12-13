# Spec: plugins on Windows keep the OpenBLAS thread limit, on purpose

(Revised 2026-12-13 after the Mac session's combined review: `browser-app` runs on the game's computer and gets the limit; the
test decided; the guide's advice exact.)

## Capability changes

None. Plugins of `leafpeek run` already get the limit (see Problem); `browser-app` gains it, which a player sees only as less
memory used.

## Problem

- On Windows, NumPy's OpenBLAS reserves memory for each logical processor when NumPy is first imported. Measured on the
  Windows PC (16 logical processors), 2026-12-13: a Python that imports NumPy and multiplies two 300x300 matrices commits
  532 MB with 19 threads without `OPENBLAS_NUM_THREADS`, and 50 MB with 4 threads with it set to 1. The same with NumPy
  imported through `cv2`: 537 MB against 54 MB.
- `leafpeek run` sets `OPENBLAS_NUM_THREADS=1` unless the player already set it (`leafpeek/cli.py` `limit_threads`, `LIMITED`
  at :44), and the host starts each plugin with a copy of its environment (`leafpeek/host/plugins.py:247`), so its plugins
  inherit the limit today. Nothing tests that or says so.
- The plugin kit imports NumPy when the plugin imports it: `leafpeek/plugin.py` → `leafpeek.engine.subscriptions` →
  `leafpeek.engine.state` → `leafpeek/extend.py` (`import numpy`). So a plugin that sets the variable after
  `from leafpeek.plugin import ...` changes nothing.
- `leafpeek browser-app` also starts plugins, on the game's computer (browser-share serves only on 127.0.0.1,
  browser_share.py:108; browser_app.py:23 reads it there; docs/displays.md:133-134), and is not in `LIMITED`.
- `leafpeek host-process` starts plugins for a server (docs/displays.md:81), not on the game's computer.
- A program that builds `leafpeek.Host` itself (examples/web_page.py) doesn't go through `limit_threads`.

## Goals

1. Plugins started by `leafpeek run` and by `leafpeek browser-app` get the core's `OPENBLAS_NUM_THREADS`. `browser-app` joins
   `LIMITED`. A test shows the value reaching a plugin started through the real launch code, and that the plugin has not
   imported NumPy before its own first line.
2. docs/plugins.md says so, and how a plugin gets more threads: assign `os.environ["OPENBLAS_NUM_THREADS"] = "4"` (plain
   assignment: under `leafpeek run` the variable is always set), only when it is `"1"` so a player's own choice is kept, before
   its first import of NumPy, of anything that imports it (such as `cv2`), or of anything from `leafpeek`. It says what that
   costs on the player's computer (about 30 MB per logical processor where NumPy uses OpenBLAS: Windows, Linux, and Macs
   without Apple silicon or with older wheels; Apple silicon with current wheels uses Accelerate, where the variable does
   nothing); that OpenCV keeps its own thread pool, set with `cv2.setNumThreads`, which this variable does not control; and that
   a program building `leafpeek.Host` itself gets no limit, for itself or its plugins.
3. design.md section 12's sentence on OpenBLAS names `browser-app` and says plugins inherit the limit.

## Non-goals

- A manifest field for the thread count: a plugin can already set it itself.
- Giving plugins NumPy's default (about 480 MB more per plugin on the game's computer on Windows).
- Widening the pool at run time (threadpoolctl): not measured here, so the guide doesn't offer it.
- Making the plugin kit stop importing NumPy (it would let a plugin set the variable after importing `leafpeek.plugin`). A
  possible later item; the documented order works today.
- `host-process`: it runs on a server; how much memory many players' plugins take there is a question for whoever builds the
  server.
- OpenCV's and other libraries' thread pools.

## Design

- **cli.py**: `LIMITED` gains `"browser-app"`; tests/test_cli_openblas.py's list of limited commands gains it.
- **Test**, in-process like tests/plugins/spills and test_logs: `monkeypatch.setenv("OPENBLAS_NUM_THREADS", "1")`, start a
  small test plugin (tests/plugins/<new>/) through the real host launch code (`Plugins`), which reports, from its first line,
  `os.environ.get("OPENBLAS_NUM_THREADS")` and `"numpy" in sys.modules`. The test asserts `"1"` and `False`, and fails if the
  launch stops passing the environment. Cleanup in `finally`, with bounded waits. The default and the player's value are
  already covered by test_cli_openblas.py.
- **docs/plugins.md**: a short section, "NumPy's threads", after "Writing one".
- **design.md section 12**: the sentence names `browser-app` and plugins.

## Acceptance criteria

1. `leafpeek browser-app` limits OpenBLAS as `run` does (test_cli_openblas.py).
2. The plugin test sees `"1"` and no NumPy before the plugin's own code; with the variable dropped from the launch's
   environment (once, by hand) it fails.
3. docs/plugins.md's section gives the opt-in (plain assignment, only from "1", before which imports), the cost and where it
   applies, `cv2.setNumThreads`, and the program building `leafpeek.Host` itself.
4. design.md section 12 says `run` and `browser-app` limit it and plugins inherit it.
5. The suite passes; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports no errors.

## Risks

- A heavy third-party plugin runs slower on Windows until its author reads the guide. The guide's section is the answer.

## Autonomous decisions

- The decision (2026-12-13). Options: A keep the limit on purpose and document it; B give plugins NumPy's default; C a manifest
  field. lp-mac: A (the game's computer comes first; leave the variable set on Macs too; no C; mention cv2's pool). The read-only
  subagent: A; measured that setting the variable before import works also through cv2; found the kit imports NumPy first, so
  the guide must say "before importing anything from leafpeek"; asked to check every command that starts plugins. Chosen: A.
- `browser-app` (review, 2026-12-13): the first draft said it ran on another computer and left it unlimited; Codex and the
  adversarial reviewer showed it runs on the game's computer. Corrected: limited. `host-process` stays unlimited (a server).
- The test (same review): in-process through `Plugins`, the variable and NumPy's absence; the player's value left to
  test_cli_openblas.py. threadpoolctl left out of the guide, not measured.
