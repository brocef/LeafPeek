# The shared look's checks

The code review of the shared look (2026-12-15, merged as f6e1ee7) found four small gaps, all confirmed by the reviewer in
scratch copies. None changes what is drawn today.

1. **docs/look.md's tables are compared only with the generator's own output.** Swapping the overlay and web size columns in
   `leafpeek/look/build.py` (around line 138) passed all 89 tests. Add two or three hand-written table rows to
   `tests/test_look.py`, as the CSS already has.
2. **Some malformed look.json files are not reported by key** (`leafpeek/look/__init__.py`, `check`, around lines 84-143): a
   loop of tone names raises RecursionError; an opacity written as text raises TypeError; `sizes.border` with no `value`
   passes `check` and fails later with a bare KeyError; a step size as text, an extra strength "3", and a colour-with-opacity
   named like an existing CSS name are accepted (the extra strength declares `--good-3` twice). Add type and key checks, and
   check that every CSS name is unique.
3. **The mark test checks which colours appear, not where** (`tests/test_look.py`, around 139-144).
4. **`python -m leafpeek.look.build` run from an installed copy rewrites the installed look.css and mark.svg** (it skips the
   docs). The output is identical; say so in the spec's terms, or refuse outside a source tree.

Origin: the shared look's code review, 2026-12-15.
