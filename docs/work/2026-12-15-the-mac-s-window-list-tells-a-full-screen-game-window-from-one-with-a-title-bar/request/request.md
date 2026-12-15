# The Mac's window list tells a full-screen game window from one with a title bar

`leafpeek/platform/mac/windows.py` (around lines 33-43) decides whether the game's window has a title bar from its size alone:
a known game size plus up to 40 pixels, at scale 1 or 2. A full-screen window whose height happens to be a known game height
plus a few pixels (for example 1920x1100) would be taken as a 1920x1080 game with a 20-pixel title bar, and the reading area
would be shifted with no warning. design.md (around line 341) already says size alone does not tell.

Asked: decide the title bar from something other than the size, such as the window's own frame against its content area, or
a check against something the core reads at a known place (the status bar), and warn when they disagree. A test with the
1920x1100 case.

Origin: Codex review of the plugin-architecture spec, 2026-12-15; the browser path there no longer uses this rule.
