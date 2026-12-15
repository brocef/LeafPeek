# Plan: the shared look

Spec: `../spec/spec.md`. Four steps; the tests pass after each. No blockers: the mockups are approved, and the
siblings that wait on this item already name it as their blocker.

Revised on 2026-12-15 after the spec and plan review (comment of 2026-12-15T16:39:51Z): one command now writes every
generated file, including `docs/look.md`'s tables; the CSS is also checked against values written in the test; the
installed wheel is checked from outside the source tree; units and scaling are defined (spec Decision 3); the light
theme promise is narrowed; and the plain mark is added (spec Decision 4).

## Step 1. The data file and its Python reader

- **Creates:** `leafpeek/look/look.json`, `leafpeek/look/__init__.py`, `tests/test_look.py`.
- **Does:**
  - `look.json` holds the spec's "The values": `themes.dark` with `colours`, `tones`, `strengths` and `with_opacity`;
    and, shared by all themes, `faces`, `steps`, `spacing`, `corners`, `sizes` and `opacities`. A colour in a theme
    is a hex or the name of a colour or tone of that theme.
  - `__init__.py` loads it once with `importlib.resources`, checks it, and offers `colour`, `tone`, `step`,
    `corners`, `face`, `weight_name`, `text` and constants for spacing, hit target, border, outline widths, focus
    ring and `DIMMED`, as the spec's Decision 2 says. A bad file raises `ValueError` naming the key.
  - No hex value appears in `__init__.py`: it only reads the JSON.
- **Tests (spec tests 2 to 6):** complete; the approved values; contrast; weights; no hand-written colour in
  `leafpeek/look/*.py`. Plus: `tone("bad", 2)` gives `#C56F61` with canopy text; an unknown name raises `KeyError`;
  a copy of the JSON with a missing tone, or a reference to no colour, fails the check (loaded from a temporary file).
- **Done when:** `.venv/bin/pytest tests/test_look.py` passes.

## Step 2. The generated files

- **Creates:** `leafpeek/look/build.py`; `leafpeek/look/look.css` and `leafpeek/look/mark.svg` (written by it, never
  edited); `docs/look.md` with its two marker lines (the words around them by hand; filled in at step 4).
- **Does:**
  - `css_text(data)` turns the JSON into one `:root { … }` block with the names and units in the spec's Decision 5,
    in a fixed order.
  - `mark_text(data)` fills the mark's template (spec Decision 4) with look colours.
  - `tables_text(data)` writes the colour, tone, strength, opacity, type, face, spacing, corner and size tables.
  - `python -m leafpeek.look.build` writes the three; options `--css`, `--mark`, `--docs` name other paths, for the
    tests. From an installed copy, where there is no `docs/look.md`, it says it skipped the tables.
- **Tests:** spec test 1 (each generated file equals what the command writes, and the failure names the command);
  running it twice gives the same bytes; spec test 7 (declarations written in the test); spec test 8 (the mark).
- **Done when:** `.venv/bin/pytest tests/test_look.py` passes.

## Step 3. Packaging

- **Changes:** `pyproject.toml`: add `"look/look.json"`, `"look/look.css"` and `"look/mark.svg"` to
  `[tool.setuptools.package-data]`.
- **Test (spec test 9):** read `pyproject.toml` with `tomllib` (as
  `test_the_development_plugin_is_left_out_of_the_package` in `tests/test_development.py` does) and check the three
  patterns; `text()` reads each file.
- **Manual check, once (spec criterion 4):** build a wheel into the scratch folder (`.venv/bin/python -m pip wheel .
  --no-deps -w <scratch>`), install it into a fresh virtual environment there, then, with the scratch folder as the
  working directory, print `leafpeek.look.__file__`, `tone("bad", 2)` and the length of each file `text()` reads.
  The output goes in the implement round.
- **Done when:** the test passes and the manual check is recorded.

## Step 4. Documentation Sync

- **`docs/look.md`:** what the look is; the generated tables; what each tone means and its mark; the units and who
  scales them (spec Decision 3); how to change the look (edit the JSON, run the command, run the tests). It says
  nothing draws with it yet, and that plugins name tones from a later version (the parent's part 3).
- **Parent's `spec/foundation.md`:** sections 2 to 5 brought to the spec's values (strengths as drawn with the bad-2
  fix, `small` and `chip` steps, `display` 30, loam, the colours with opacity), each section ending "values:
  `docs/look.md`". The parent's plan names `build.py` in place of `build_css.py`.
- **`docs/design.md` [Design-Decision]:** one paragraph in 12.8: the look lives in `leafpeek/look/look.json`; the
  overlay will read it through `leafpeek.look`, the pages through the generated `look.css`.
- **`CONTRIBUTING.md` [Development-Workflow]:** one line under "Checking each change": after editing `look.json`, run
  `python -m leafpeek.look.build`; never edit what it writes by hand.
- **`AGENTS.md` [Agent-Rules]:** the same rule, one line under "Working here".
- **`docs/brand/README.md`:** the plain mark is `leafpeek/look/mark.svg`, written from the look.
- **Taxonomy:** `tcw taxonomy add look`, a Vocabulary term: "LeafPeek's shared visual foundation: colours, tones,
  type, spacing and corners, kept in `leafpeek/look/look.json` and read by the overlay and the web pages."
- **Not fired:** README (all three entries), `examples/`, `docs/plugins.md`, `docs/displays.md`,
  `docs/compatibility.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, release notes. Nothing a
  player, a plugin author or a program using the package sees changes yet; `leafpeek.look` is not exported from
  `leafpeek`.
- **Done when:** `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.

## Verification

What the tests cannot check:

- That the values look right: the orchestrator opens `docs/look.md` beside the parent's `mockups/foundation.html`
  (QA plan scenario 2). The one intended difference is bad strength 2.
- That nothing visible changed (QA plan scenario 1): nothing reads `leafpeek.look` yet, so this holds by
  construction; a search for `leafpeek.look` outside `leafpeek/look/` and `tests/` confirms it.
- That the mark reads well at 14 and 16 pixels: looked at once, rendered small.
- That the web library's copies stay in step: the web item's part 1 tests it, against the source.

## Spec criteria covered

| Criterion | Step |
|---|---|
| 1 | 1 |
| 2 | 2 |
| 3 | 1, 2, 3 |
| 4 | 1, 3 |
| 5 | 4 |
| 6 | 4 |
