# Give build-templates clear messages instead of tracebacks, and handle large frames at normal size

## What and why

Found in review of `2026-12-06-read-levels-whose-digits-include-5-to-9` (comment 20261206T165324Z). `leafpeek build-templates`
is how the owner adds a template (for example a new level digit) after a recording; when something is wrong it should say what,
in one line, not print a Python traceback with the message on its last line.

Written during an unattended run (2026-12-06); the owner was not asked. Assumptions are marked.

## Product changes

1. Every refusal of `build-templates` (both the full build and `--levels-only`) is one line naming the frame and the reason,
   with a non-zero exit, and nothing written.
2. A frame name without ":" says how frames are named (`RECORDING:FRAME`).
3. A label whose level is empty is refused as "no label with the level", not as a tiles mismatch.
4. A frame 1440 or more pixels tall from an interface drawn at normal size can be used with `--levels-only`.
5. The data test of the level-up from 44 to 45 leaves out exactly the 3 frames known to have no status bar (000063 to 000065),
   not every frame with that reason.

## Out of scope

Other commands' error output (assumption: only build-templates was found wanting).

## References

- `leafpeek/tools/build_templates.py` (`add_levels`, `run`), `leafpeek/cli.py` (`main`), `tests/test_build_templates.py`,
  `tests/test_status_bar_recordings.py`.
