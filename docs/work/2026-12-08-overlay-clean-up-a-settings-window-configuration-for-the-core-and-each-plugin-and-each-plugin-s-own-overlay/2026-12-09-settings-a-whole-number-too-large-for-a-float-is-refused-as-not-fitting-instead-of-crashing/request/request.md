Found by plan review 1 of the "keep a number exactly" item (2026-12-09). `Setting.fit` (leafpeek/host/settings.py:70) calls `math.isfinite(value)` on a whole number before turning it into a float, and `_declaration` (:135) does the same for a minimum or maximum. A whole number too large for a float (for example `text_size: 1` followed by 400 zeros) raises OverflowError instead of "does not fit":
- in a core settings file at start, `Host._open_settings` (host.py:79-80) has no guard, so LeafPeek fails to start;
- while running, `check` fails inside `_run`'s catch-all and is logged once as "the host failed", without naming the setting;
- in a plugin.yaml, `declarations()` (:162-165) catches only ValueError, so loading the plugins fails;
- from a display, `_check_setting` (host.py:162-172) gets OverflowError instead of ValueError.
Treat such a number as not fitting (compare its size with the largest float, or catch OverflowError) in `fit` and `_declaration`, and add tests for a 400-digit value in a file, in a declaration and from a display. Reproduction: /private/tmp/claude-501/s/838861347434/scratchpad/ov/core.yaml.
