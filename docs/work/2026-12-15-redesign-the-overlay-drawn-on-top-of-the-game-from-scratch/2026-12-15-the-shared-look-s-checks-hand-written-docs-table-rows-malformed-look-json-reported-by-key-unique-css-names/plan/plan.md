# Plan: the shared look's checks

This plan builds the spec beside it (`../spec/spec.md`). Line numbers are those on main at commit fc6c642b.

## Corrections found while building (2026-12-18)

- Step 6 also changes `tests/test_built_app.py`. `test_a_look_change_needs_no_node_and_no_rebuild` runs the look's build in a copy
  holding only `leafpeek/`, which is now refused. The test copies `pyproject.toml` and `docs/look.md` too.
- The worktree check is on main, so step 6's check comes second, and a test holds that order.
- `docs/capabilities/tools/writes-stay-in-own-tree` is newer than this plan and needed a clause; the "Taxonomy and capabilities"
  row below no longer holds for it.
- Error messages show values as JSON writes them, not with `!r` (spec, "Decided while building").

## Where the work happens

- In a Git worktree of its own on the Mac. From the worktree's top folder, run the tests with
  `/Users/brian/Projects/LeafPeek/.venv/bin/pytest` (the root `conftest.py` makes that test the worktree's code).
- **Never run `python -m leafpeek.look.build` against the repository or the worktree.** Nothing in this change alters
  what it writes, and acceptance criterion 8 requires those files to stay byte for byte the same. The checks that need
  the command (Verification, items 1 and 2) run it in a scratch copy under `/private/tmp`, from that copy's top folder,
  with `PYTHONPATH` set to the copy and without `-I`.
- Every step leaves `tests/test_look.py` and the full suite passing.

## Order of the two checks at the start of `build.main`

The item `2026-12-15-leafpeek-tables-update-run-from-the-main-tree-s-program-inside-a-git-worktree-…` (at plan) adds a
check to the same command: it refuses, with exit status 1, when the copy of LeafPeek the working folder is in is not the
copy whose code is running, and prints the command to run instead. This item adds a refusal, with exit status 2, when the
running copy is not a source tree.

They run in this order, both before the arguments are read and before any file is opened:

1. **The worktree item's check first.** When an installed copy is started from a folder inside a copy of the repository,
   that check's message tells the person the exact command that runs the repository's own code, which is the useful
   answer. Run second, it would never be reached in that case, and the person would read only "runs only in a copy of
   the repository" while standing in one.
2. **This item's source-tree check second.** It is reached only when the working folder is in no copy, or in the running
   copy itself; then the question left is whether the running copy is a source tree.

Neither item blocks the other. Whichever lands second puts its check in this order beside the other one, and runs both
items' tests. The two never disagree on a case both refuse: each only refuses, and neither writes.

## Steps

### Step 1: hand-written table rows and the mark by place (tests only)

Changes `tests/test_look.py` only. Today's code passes these tests; they fail only on a wrong generator.

- Add a list `TABLE_ROWS` after `DECLARATIONS` (line 53) holding exactly the seven lines of spec Decision 1, with a
  comment saying they are written by hand so that a swapped column fails (as `DECLARATIONS` is for the CSS). Add
  `test_the_tables_hold_rows_written_by_hand`, parametrised over `TABLE_ROWS`, asserting that
  `(REPOSITORY / "docs" / "look.md").read_text(encoding="utf-8").splitlines().count(row) == 1`. All seven lines were
  checked to occur exactly once in today's `docs/look.md`.
- Replace `test_the_mark_is_svg_in_look_colours` (lines 149-154) with `test_the_mark_has_each_colour_in_its_place`. It
  parses `mark.svg` with `ElementTree`, keeps the check that the root is an SVG element, and asserts that the shapes
  (children of the root other than `title`, in the SVG namespace) are exactly these four, in this order, with these
  attributes, the hex written by hand:
  - `path`: `fill="#17211E"`, `stroke="#7FD68A"`;
  - `circle` with `r="7.5"`: `fill="#ECE7D8"`;
  - `circle` with `r="4.75"`: `fill="#17211E"`;
  - `circle` with `r="2"`: `fill="#9FB7FF"`.
  A comment names the icon these come from (`docs/brand/leafpeek-icon.svg`) and spec Decision 4.

Done when: `tests/test_look.py` passes, and Verification items 1 and 2 show each new test failing on the swap it is for.

### Step 2: reading look.json refuses a key written twice

Changes `leafpeek/look/__init__.py`, `leafpeek/look/build.py`, `tests/test_look.py`.

- In `leafpeek/look/__init__.py`, add `parse(content: str) -> dict`. It calls `json.loads` with an
  `object_pairs_hook` that builds each object as a plain dict and, when a key repeats, remembers it (for example in a
  dict subclass with a `twice` list). After parsing, a walk from the top finds the first object with a repeated key and
  raises `ValueError(f"look.json: {path} is written twice")`, where `path` is the dotted path to the key (for two
  `canopy` colours, `themes.dark.colours.canopy`; list items count by their index from 0). It returns the data built of
  plain dicts and lists only, so nothing else sees the subclass.
- `load` (line 147-150) becomes `check(parse(content))`.
- `build.main` (line 172) becomes `check(parse((FOLDER / "look.json").read_text(encoding="utf-8")))`; `build` imports
  `parse`.
- Tests: `test_a_key_written_twice_is_refused_by_load` writes a look.json text with a second `"canopy": {...}` under
  `colours` (made by string replacement on the real file's text, which keeps the first) and asserts `look.load` raises
  ValueError matching `look.json: themes.dark.colours.canopy`.
  `test_a_key_written_twice_is_refused_by_the_command` puts the same text in a temporary folder, sets `build.FOLDER` to
  it with `monkeypatch`, calls `build.main` with `--css`, `--mark`, `--docs` and `--library` all inside a second
  temporary folder, asserts the same ValueError, and asserts that second folder is still empty.

Done when: `tests/test_look.py` passes (criterion 4).

### Step 3: one function for the CSS declarations (no change to the output)

Changes `leafpeek/look/__init__.py`, `leafpeek/look/build.py`, `tests/test_look.py`.

- Move `number` (build.py line 38-40), `_rgba` (line 47-48) and `_tracking` (line 51-52) into
  `leafpeek/look/__init__.py`, unchanged. `build.py` imports `number` and `_tracking` from there for the tables (lines
  132-146) and drops its own copies. `_hex` in build.py stays.
- Add `css_declarations(data: dict, theme_name: str = THEME) -> list[tuple[str, list[tuple[str, str, str]]]]` to
  `leafpeek/look/__init__.py`: the sections of the `:root` block in order, each a comment text and its declarations as
  (CSS name without `--`, the dotted key it comes from, the value text). It holds exactly what `css_text` (build.py line
  63-95) writes today, section by section, with these keys:

  | Names | Key |
  |---|---|
  | each colour | `themes.<theme>.colours.<name>` |
  | `<tone>`, `<tone>-chip`, `<tone>-chip-text` | `themes.<theme>.tones.<tone>` |
  | `<tone>-<level>`, `<tone>-<level>-text` | `themes.<theme>.strengths.<tone>.<level>`; level 3 from `themes.<theme>.tones.<tone>` |
  | each colour with opacity | `themes.<theme>.with_opacity.<name>` |
  | each opacity | `opacities.<name>` |
  | each corner's `css` | `corners.<name>.css` |
  | `s1` … | `spacing.<index from 0>` |
  | each size's `css`, where not `null` | `sizes.<name>.css` |
  | `face`, `mono` | `faces.system.web`, `faces.mono.web` |
  | `type-<step>-size`, `-weight`, `-line`, `-tracking` | `steps.<step>` |

  The eight section comments are always present, as today, even if a section were empty. `css_declarations` never
  calls `check` (Step 5 has `check` call it).
- `build.css_text` keeps its first line (`check(data)`) and then writes the header, `:root {`, each section's comment
  line and `  --{name}: {value};` for each declaration, and `}`, from `css_declarations(data)`.
- Test: `test_the_css_names_are_those_look_css_declares` asserts that the names from `css_declarations(DATA)` equal the
  names of every line of `look.css` matching `^  --([^:]+): ` in order, and that none repeats (criterion 5).

Done when: `tests/test_look.py` passes. `test_each_generated_file_is_what_the_command_writes` proves `look.css` is byte
for byte the same.

### Step 4: `check` checks every type and refuses a loop of names

Changes `leafpeek/look/__init__.py`, `tests/test_look.py`. This is the riskiest step; it comes after the parsing and the
declarations exist and before the names rule, so a failure here is about types only.

In `leafpeek/look/__init__.py`:

- `_need` (line 76-81) names each missing key by its full path: `look.json: sizes.border.value is missing` (more than
  one: each path, comma-separated). Its "is not an object" message stays.
- Add small helpers, each raising `ValueError` starting `look.json: <path>`:
  - `_number(value, path, *, above=None, at_least=None, at_most=None)`: a number is an `int` or `float` that is not a
    `bool` and is finite (`math.isfinite`); the message shows the value with `!r`, so text such as `"0.9"` reads as text
    (spec's example, `look.json: themes.dark.with_opacity.glass.opacity is '0.9', not a number`).
  - `_whole(value, path, low, high)`: an `int`, not a `bool`, from `low` to `high`.
  - `_text(value, path)`: a `str` with `value.splitlines()` in `([], [value])` (one line) and no `|`.
  - `_text_or_null(value, path)` for `mark` and `price_mark`; `_flag(value, path)` for `shows_age` (`True` or `False`).
- `resolve` (line 84-94) gains a keyword `followed: tuple[str, ...] = ()`. When `value` is already in `followed` (a tone
  leading back to itself, directly or through others), it raises
  `ValueError(f"look.json: {where} is a loop of names: {' → '.join((*followed, value))}")`. A tone whose colour is its
  own name is then a loop too (today it falls through to "neither a hex … nor a colour's name"). When it follows a tone
  it passes `(*followed, value)`. The calls from `colour` and `tone` (lines 168-184) are unchanged.
- `check` is rewritten in two passes per theme so that `resolve` only ever reads objects already checked:
  1. **Shapes**: the keys `_need` requires today, plus: each colour an object with `hex` (as today) and `use` (text);
     each tone an object with `colour`, `chip_text`, `means`; `means` text; `mark` and `price_mark`, where given, text
     or `null`; `shows_age`, where given, `true` or `false`; `strengths` with exactly the keys `good` and `bad`
     (anything else: `look.json: themes.<t>.strengths.<name> is not a tone with strengths: only good and bad`), each an
     object with exactly the levels `"1"` and `"2"` (anything else: `look.json: themes.<t>.strengths.<tone>.<level> is
     not a level: only 1 and 2; 3 is the tone's own colour`), each level an object with `fill` and `text`; each colour
     with opacity an object with `colour`, `opacity` (a number from 0 to 1) and `use` (text).
  2. **Colours**: every tone's `colour`, `chip_fill` (where given) and `chip_text`, every level's `fill` and `text`, and
     every colour with opacity's `colour` resolve.

  Then, outside the themes, in this order: `faces` (each an object; `web`, `mac`, `windows` text); `steps` (each an
  object; `face` names a face, as today; `weight` whole from 1 to 1000; `overlay` `null` or an object with `size` and
  `line` above 0; `web` an object with `size` and `line` above 0 and `tracking` a number; `use` text); `spacing` (a list,
  each item a number above 0, its path `spacing.<index from 0>`); `corners` (each an object; `large` and `small` numbers
  0 or more; `css` text; `use` text); `sizes` (each an object; `value` a number 0 or more; `css` text or `null`; `use`
  text); `opacities` (`dimmed` required as today; each an object; `value` a number from 0 to 1; `use` text).

  `check` still returns `data` unchanged, and still checks every theme under `themes`.
- Tests: one parametrised test, `test_a_broken_file_is_refused_by_key`, with one case per change below, each written
  with `_broken` (line 232-237) and asserting `pytest.raises(ValueError)` on `look.load(path)` (any other kind of error
  fails the test, which is criterion 3), a message starting `look.json: `, and every listed text in it:

  | Case | Change | The message contains |
  |---|---|---|
  | tone-loop | `tones.warning.colour = "unknown"`, `tones.unknown.colour = "warning"` | `themes.dark.tones.`, `warning`, `unknown` |
  | opacity-text | `with_opacity.glass.opacity = "0.9"` | `themes.dark.with_opacity.glass.opacity` |
  | border-no-value | delete `sizes.border.value` | `sizes.border.value` |
  | border-no-css | delete `sizes.border.css` | `sizes.border.css` |
  | dimmed-no-value | delete `opacities.dimmed.value` | `opacities.dimmed.value` |
  | size-px | `steps.body.web.size = "12px"` | `steps.body.web.size` |
  | tracking-em | `steps.body.web.tracking = "0.1em"` | `steps.body.web.tracking` |
  | size-as-text | `steps.body.web.size = "12"` | `steps.body.web.size` |
  | weight-bold | `steps.body.weight = "bold"` | `steps.body.weight` |
  | corner-text | `corners.chip.large = "5"` | `corners.chip.large` |
  | strength-3 | add `strengths.good."3" = {"fill": "good", "text": "canopy"}` | `themes.dark.strengths.good.3` |
  | strength-x | add `strengths.good.x` likewise | `themes.dark.strengths.good.x` |
  | colour-no-use | delete `colours.bark.use` | `themes.dark.colours.bark.use` |
  | step-no-use | delete `steps.body.use` | `steps.body.use` |
  | mark-number | `tones.good.mark = 1` | `themes.dark.tones.good.mark` |
  | spacing-true | `spacing[2] = true` | `spacing.2` |
  | face-web-number | `faces.mono.web = 1` | `faces.mono.web` |

  The four existing broken-file tests (lines 240-261) stay as they are.

Done when: `tests/test_look.py` and the full suite pass (the real file passes every rule; the import at line 160 would
fail every test otherwise).

### Step 5: every CSS name unique and valid

Changes `leafpeek/look/__init__.py`, `tests/test_look.py`.

- Add `CSS_NAME = re.compile(r"[a-z][a-z0-9-]*")` beside `_HEX`.
- At the end of `check`, for each theme name under `themes`, take the names and keys from
  `css_declarations(data, theme_name)` and refuse, in this order:
  - a name that does not fully match `CSS_NAME`: `look.json: <key> gives the CSS name '--<name>', not a CSS name (a
    lowercase letter, then lowercase letters, digits and hyphens)`;
  - a name already seen: `look.json: --<name> comes from both <first key> and <second key>`.
- Tests: four more cases in the parametrised test of Step 4:

  | Case | Change | The message contains |
  |---|---|---|
  | opacity-named-canopy | add `with_opacity.canopy = {"colour": "vellum", "opacity": 0.5, "use": "x"}` | `themes.dark.colours.canopy`, `themes.dark.with_opacity.canopy` |
  | corner-css-canopy | `corners.chip.css = "canopy"` | `themes.dark.colours.canopy`, `corners.chip.css` |
  | corner-css-space | `corners.chip.css = "leaf chip"` | `corners.chip.css` |
  | colour-good-chip | add `colours."good-chip" = {"hex": "#7FD68A", "use": "x"}` | `themes.dark.colours.good-chip`, `themes.dark.tones.good` |

Done when: `tests/test_look.py` and the full suite pass. With Step 4, every row of the spec's Problem section 2 table has
a case (criterion 2).

### Step 6: the command refuses outside a source tree

Changes `leafpeek/look/build.py`, `tests/test_look.py`.

- Add `TREE = FOLDER.parents[1]` beside `DOCUMENT` and `LIBRARY`, with a comment: a source tree holds both
  `pyproject.toml` and `docs/look.md`; an installed copy has neither beside it.
- At the start of `main`, before `parser.parse_args` (and after the worktree item's check, if it has landed; see the
  section on their order): if `(TREE / "pyproject.toml").is_file()` and `(TREE / "docs" / "look.md").is_file()` are not
  both true, print to standard error
  `python -m leafpeek.look.build runs only in a copy of the LeafPeek repository: {TREE} has no pyproject.toml and
  docs/look.md. Nothing was written.` and `raise SystemExit(2)`. `main` reads `TREE` when it is called, so a test can
  replace it. Because the check comes before the arguments are read, it holds whatever options are given, `--help`
  included.
- The module docstring (lines 1-6) gains one sentence: it runs only in a copy of the repository, and refuses in an
  installed copy, whose files are never the place to change the look.
- Tests:
  - `test_the_command_refuses_outside_a_source_tree`: sets `build.TREE` to an empty temporary folder with `monkeypatch`;
    calls `build.main` with `--css`, `--mark`, `--docs` and `--library` all inside a second temporary folder (never the
    defaults, so a missing refusal could not write into the repository); asserts `SystemExit` with code 2, that standard
    error contains `runs only in a copy of the LeafPeek repository` and the first folder's path, that standard output is
    empty, and that both temporary folders are still empty.
  - The same with `["--help"]` only: exit code 2, not 0.
  - The existing `test_the_command_writes_the_same_bytes_twice` and `test_the_command_says_when_there_is_no_document`
    (lines 93-119) pass unchanged: the repository, and a worktree of it, is a source tree.

Done when: `tests/test_look.py` and the full suite pass (criterion 7).

### Step 7: documentation and records

See the Documentation Sync block. Then run `.venv/bin/pytest` (in full), `.venv/bin/leafpeek check-rules leafpeek/`
(exit 0) and `tcw validate`.

Done when: all three pass, and `git diff main --stat` lists no change to `leafpeek/look/look.json`,
`leafpeek/look/look.css`, `leafpeek/look/mark.svg` or `web/library/look/`, and `git diff main -- docs/look.md` touches
only "How to change the look" (criterion 8).

## Documentation Sync

| Entry | Fires? | What to do |
|---|---|---|
| `docs/look.md` (spec, criterion 10; no named entry) | yes | "How to change the look", step 2 (line 49-50): add that the command runs only in a copy of the repository and refuses in an installed copy. Do not touch anything between the generated tables' marker lines. |
| `CONTRIBUTING.md` — [Development-Workflow] | yes | Line 29-30: after "run `.venv/bin/python -m leafpeek.look.build`", say it runs only in a copy of the repository. One clause; the detail stays in docs/look.md. |
| `AGENTS.md` — [Agent-Rules] | no | Agents run the command in the repository already (line 39-41); no rule or command they follow changes. The worktree item changes the "from a worktree" part. |
| `docs/design.md` — [Design-Decision] | no | "The shared look" (line 1863-1872) describes what the look is and what the command writes, which does not change. Where it may be run is tooling, recorded in docs/look.md. |
| `README.md` — [Public-API], [Public-CLI-API], [Public-Engine-API] | no | No `leafpeek` command, option or exported name changes; `leafpeek.look` is not in the exported list. |
| `examples/`, `examples/web_page.py`, `docs/plugins.md`, `docs/displays.md` | no | Nothing a plugin or display uses changes; `look.css` is byte for byte the same. |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Not touched by this change. |
| `docs/compatibility.md` — [Compatibility] | no | No system, picture source, window size or reader limit changes. |
| `docs/release-notes/upcoming/` — [User-Visible] | no | Checks and tooling for whoever edits the look; nothing a player or plugin author notices. |
| Taxonomy and capabilities | no | `capabilities.yaml` declares no change; the `look` term already covers the file. |

## Verification

What the tests in the repository cannot show by themselves. Each is done at implement, in a scratch copy, and reported.

1. **The table rows catch a swapped column (criterion 1).** Copy the worktree without its `.git` to
   `/private/tmp/look-check-tables` (`rsync -a --exclude .git <worktree>/ /private/tmp/look-check-tables/`).
   In the copy, swap the second and third values of the `rows.append(...)` at `leafpeek/look/build.py:140` (overlay and
   web size). From the copy's top folder run `PYTHONPATH=/private/tmp/look-check-tables
   /Users/brian/Projects/LeafPeek/.venv/bin/python -m leafpeek.look.build`, then
   `/Users/brian/Projects/LeafPeek/.venv/bin/pytest tests/test_look.py`. Expected: `test_the_tables_hold_rows_written_by_hand`
   fails for the three type rows; `test_the_tables_in_docs_look_md_are_what_the_command_writes` passes (which is why
   the new test is needed).
2. **The mark test catches swapped colours (criterion 6).** In a fresh copy, `/private/tmp/look-check-mark`, swap
   `{canopy}` and `{vellum}` in `MARK` (`leafpeek/look/build.py:30-31`), run the command as in item 1, then the tests.
   Expected: `test_the_mark_has_each_colour_in_its_place` fails; the "is what the command writes" tests pass.
3. **The repository's generated files are untouched (criterion 8).** As in Step 7, by `git diff`.
4. Delete both scratch copies afterwards.

## Review slices

For the review stage, about 150 lines each, sliced by concern:

1. **Reading and types**: `leafpeek/look/__init__.py`'s `parse`, `_need`, the helpers, `resolve` and `check` (Steps 2,
   4 and 5's check code). Contract: every row of the spec's Problem section 2 table refused with a ValueError naming the
   key; today's file accepted; no other kind of error escapes `check`.
2. **Declarations and the command**: `css_declarations` and the moved helpers in `leafpeek/look/__init__.py`, and every
   change to `leafpeek/look/build.py` (Steps 3 and 6). Contract: `look.css` byte for byte the same; the names `check`
   sees are the names `css_text` writes; the refusal comes before any file is opened, in the order this plan gives
   beside the worktree item's check.
3. **Tests for the file**: the parametrised broken-file test, the key-twice tests and the CSS-names test in
   `tests/test_look.py` (Steps 2 to 5). Contract: one case per row, each checking the dotted path; no test writes into
   the repository.
4. **Tests for what is written, and the documents**: the table rows, the mark test and the refusal tests in
   `tests/test_look.py`, and the changes to `docs/look.md` and `CONTRIBUTING.md` (Steps 1, 6 and 7). Contract: hex and
   rows written by hand; the refusal tests pass only places in temporary folders.

If the worktree item has landed by then, a fifth slice reviews `build.main`'s start with both checks together.

## Self-review against the spec

| Criterion | Step |
|---|---|
| 1. Tables by hand | 1, Verification 1 |
| 2. Each broken file named by key | 4, 5 |
| 3. Only ValueError | 4 (`pytest.raises(ValueError)` per case; `check` itself refuses, so the generator is never reached) |
| 4. A key twice | 2 |
| 5. CSS names match | 3 (test), 5 (the rule) |
| 6. Mark by place | 1, Verification 2 |
| 7. Refused outside a source tree | 6 |
| 8. Nothing drawn changes | 7, Verification 3 |
| 9. The real file passes | every step; 7 |
| 10. Docs say it | 7, Documentation Sync |

Every step traces to a criterion. No blockers are recorded: the worktree item and this one can land in either order.
