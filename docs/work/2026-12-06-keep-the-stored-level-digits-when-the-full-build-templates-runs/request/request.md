# Keep the stored level digits when the full build-templates runs

## What and why

The full `leafpeek build-templates` rewrote `level.json` with only the digits its frames show, so running it on the documented
building frames (levels 40 and 41) would drop the 2, 3 and 5 added with `--levels-only`, and the level (and EXP gained) at
42, 43 or 45 could no longer be read. Found by the reviewer of
`2026-12-06-make-the-full-build-templates-refuse-a-level-whose-digits-do-not-match-the-badge-and-honour-the-exp-format`
(comment 20261206T175142Z), reproduced on a scratch copy.

Written during an unattended run (2026-12-06); the owner was not asked.

## Product changes

The full build keeps every stored level digit its frames do not show, and refuses a frame whose digit differs from the stored
one. A label whose `exp_format` is empty is taken as number and percentage.

## Out of scope

A way to replace stored digits on purpose (assumption: rare; the design says to remove them from `level.json` by hand).

## References

`leafpeek/tools/build_templates.py` `_build`; `tests/test_build_templates.py`; design's tools list.
