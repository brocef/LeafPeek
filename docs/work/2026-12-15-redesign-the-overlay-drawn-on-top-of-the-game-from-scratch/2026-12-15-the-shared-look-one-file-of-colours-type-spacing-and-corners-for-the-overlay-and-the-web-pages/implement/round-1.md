# Implement round 1: the shared look

The first implement round. It answers the spec and plan review (comment 2026-12-15T16:39:51Z, NOT DONE, every finding
under "Belongs to this change" accepted by the orchestrator), the orchestrator's decisions (2026-12-15T16:38:17Z) and the
owner's comment on the icon (2026-12-15T16:56:04Z).

Branch and worktree: `2026-12-15-the-shared-look-one-file-of-colours-type-spacing-and-corners-for-the-overlay-and-the-web-pages`,
in `.claude/worktrees/` under the same name. Not merged.

## The spec and plan, revised first

Each review finding, and what changed:

1. **Drift, incomplete.** One command, `python -m leafpeek.look.build`, now writes `look.css`, `mark.svg` and every value
   table in `docs/look.md` (between two marker lines). Spec test 1 compares all three with what it would write, so a
   wrong strength, size, weight, line, tracking, corner, spacing or opacity in the document fails, not only a colour.
   New spec test 7 lists 51 CSS declarations written out by hand (units, opacity, type, corners, sizes), so a wrong
   generator fails too.
2. **Packaging.** Criterion 4 now requires a fresh environment with only the wheel, run from outside the source tree,
   with the import location checked and all three files read. Done below.
3. **Overlay use.** Decision 2 now says nothing reads the look yet and names its future readers (the Mac's drawing,
   button and dialog views; Windows' drawing and GDI controls).
4. **Units.** New Decision 3: what a number means on each side, a table of who applies each scale (look: nothing; host:
   interface scale and text size; canvas: its own scale, which already holds Retina or Windows' display scaling), and
   that only the Windows canvas rounds, once. The weight test is said to prove only the policy; passing the weight to
   font creation and Windows' font caches is left to the parent's part 2.
5. **Light theme.** Narrowed: the format has room for a second theme; the item that adds one decides and tests how it
   is chosen.
6. **Weaker checks.** Covered by 1 and 2.

From the comments: the medium-red chip is `#C56F61` (spec, Risks, now says the orchestrator confirmed it); the browser
tool pages are out of scope, moved to the web app item (Non-goals); the icon decision is new Decision 4 (below).

"Needs a separate change" from the review: the spec's Risks now say the web item's test must compare its copies with
`leafpeek/look/`, not only with each other. Native adoption stays with the parent's part 2. Neither is built here.

## The icon decision

- **Packaged: a plain mark**, `leafpeek/look/mark.svg`: the leaf-corner outline and the eye, drawn by hand from
  `leafpeek-icon.svg`'s shapes on a 32-unit grid. Its template lives in `build.py` with look colour names (canopy, good,
  vellum, lantern), so the mark follows the look and the overlay's dock and the web app share one file. Rendered at 16,
  64 and 256 pixels and looked at: it reads at 16.
- **Not packaged: the full icon.** Nothing shows it large yet. Tidying its rough SVG goes to the item that first does
  (the web app item, for its large icon). `docs/brand/README.md` says so.

## What was done, step by step

| Plan step | What |
|---|---|
| 1 | `leafpeek/look/look.json` (themes.dark: colours, tones, strengths, colours with opacity; shared: faces, steps, spacing, corners, sizes, opacities). `leafpeek/look/__init__.py`: `check`, `load`, `text`, `colour`, `tone`, `step`, `face`, `corners`, `weight_name`, and `SPACING`, `BORDER`, `OUTLINES`, `FOCUS_WIDTH`, `FOCUS_OFFSET`, `HIT_TARGET`, `DIMMED`. A theme colour may be a hex or the name of a colour or tone. |
| 2 | `leafpeek/look/build.py` (`css_text`, `mark_text`, `tables_text`, `with_tables`, `main` with `--css`, `--mark`, `--docs`); `look.css`, `mark.svg` and `docs/look.md`'s tables written by it. |
| 3 | `pyproject.toml` packages `look/look.json`, `look/look.css`, `look/mark.svg`. |
| 4 | `docs/look.md`; parent's `foundation.md` sections 2 to 5 brought to the values, each pointing to `docs/look.md`; parent's plan names `build.py`; `docs/design.md` 12.8 (one paragraph); `CONTRIBUTING.md` and `AGENTS.md` (one rule each); `docs/brand/README.md`; taxonomy term `look`. |

## Tests, run just now

- `tests/test_look.py`: 89 passed.
- Seen red first: the whole file failed to import before the code existed. Then, each break undone after: a hand edit
  of `look.css` (3 fail); the generator writing opacity × 100, regenerated (5 fail, the hand-written declarations);
  one weight changed in `docs/look.md`'s table (2 fail); bad 2 put back to the mockup's `#BF6152` and regenerated
  (4 fail, contrast among them); a hex added to `build.py` (1 fail).
- Full suite, from the worktree with the main tree's `.venv/bin/pytest -p no:cacheprovider -v`, after merging main
  (28bea87): 3,553 passed, 46 skipped (the owner-data and live tests), in 16 minutes. An earlier run, before the merge,
  stopped at 84% with "Fatal Python error" and exit code 144, with no failure before it and no detail after; the rerun
  with every test's name logged passed whole, so it was not repeatable and its cause is unknown.
- `leafpeek check-rules leafpeek/`, the main tree's command after merging main's fix for worktrees: "No forbidden names
  found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

Wheel, criterion 4 (built with `pip wheel . --no-deps`, installed into a fresh `venv` in the scratch folder, run with
`python -I` from that folder):

```
cwd /private/tmp/claude-501/s/492684892773/scratchpad/wheel
module /private/tmp/claude-501/s/492684892773/scratchpad/wheel/env/lib/python3.14/site-packages/leafpeek/look/__init__.py
bad 2 #C56F61 #17211E True
step body Step(size=12, line=16, weight=400, face='system') corners Corners(large=10, small=2)
look.json 5320
look.css 3042
mark.svg 605
```

## What the plan or spec got wrong

- **The command's name.** `build_css` became `build`, since it now writes three things. The parent's plan said
  `build_css.py`; fixed there.
- **Test 7 as first written** (names and hexes in two tables) could not catch most wrong values; replaced by generating
  every table (review finding 1).
- **The CSS names.** Decision 5 listed `--neutral-chip` alone; every tone now gets `--<tone>-chip` and
  `--<tone>-chip-text`, plus `--neutral`, `--dimmed`, `--leaf-mark`, `--border` and the outline widths, so the web needs
  no value outside the file. Written into the spec.
- **`text()`** was not in the plan: the local web server needs the packaged CSS and mark without knowing where LeafPeek
  is installed. Added to Decision 2.
- **A test that will be removed:** `test_nothing_reads_the_look_yet` holds QA scenario 1 by construction; the parent's
  part 2 deletes it when the canvases start reading the look.

## Records changed

`docs/look.md` (new), `docs/design.md`, `CONTRIBUTING.md`, `AGENTS.md`, `docs/brand/README.md`, the parent's
`spec/foundation.md` and `plan/plan.md`, this item's spec and plan, `docs/taxonomy/look/` (new term, as
`capabilities.yaml` declares). No capability changes (none declared). Documentation entries: [Design-Decision],
[Development-Workflow] and [Agent-Rules] fired and are updated; README (all three), `examples/`, `docs/plugins.md`,
`docs/displays.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `docs/compatibility.md` and release notes
did not fire: nothing a player, plugin author or program using `leafpeek` sees changes, and `leafpeek.look` is not
exported from `leafpeek`.
