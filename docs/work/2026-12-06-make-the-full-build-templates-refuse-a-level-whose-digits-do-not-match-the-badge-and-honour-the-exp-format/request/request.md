# Make the full build-templates refuse a level whose digits do not match the badge, and honour the EXP format

## What and why

Found in review round 2 of `2026-12-06-give-build-templates-clear-messages-instead-of-tracebacks-and-handle-large-frames-at-normal-size`
(comment 20261206T174333Z). The full `leafpeek build-templates` (without `--levels-only`) could store a level digit from the
wrong tile, and its checks are weaker than `--levels-only`'s. A wrong template makes every later reading of that digit wrong.

Written during an unattended run (2026-12-06); the owner was not asked.

## Product changes

The full build refuses, in one line and writing nothing: a label whose level has a different number of digits from the badge;
a level digit that differs between two frames; a label whose `exp_format` is not "number and percentage" (the only layout it
can draw the label's text in); no frames at all.

## Out of scope

Building templates for the percentage-only EXP layout (assumption: it waits for a recording of it, see the inbox item about
level 57).

## References

`leafpeek/tools/build_templates.py` `_build`; `tests/test_build_templates.py`.
