# Spec: the shared look's checks

The code review of the shared look found four gaps in how its file and what is written from it are checked. All four
still hold on main as of 2026-12-16 (commit 991c962c), after today's changes to `leafpeek/look/build.py` and
`tests/test_look.py` (the web library's copies of the look). This spec closes them, and a few more of the same kind
that the sweep found.

## Capability changes

| Capability | Change |
|---|---|
| `tools/writes-stay-in-own-tree` | Changed (found while building): the look's build refuses in an installed copy. Nothing a player, a plugin author or a web page sees changes. |
| Taxonomy | none. `look` already names the file and what reads it. |

## Problem

Each gap was shown again on 2026-12-16, in a scratch copy under `/private/tmp`, not in the repository.

### 1. The type table's columns can be swapped unnoticed

`tests/test_look.py:75-77` compares `docs/look.md`'s tables with `build.tables_text`, the generator's own output.
`tests/test_look.py:80-83` checks only that some values appear somewhere in the tables.

So a mistake in the generator, followed by running it, passes. Swapping the overlay and web columns of the type table
(`leafpeek/look/build.py:140`) and running `python -m leafpeek.look.build` left all 90 tests in `tests/test_look.py`
passing. The CSS already has hand-written lines for this reason (`tests/test_look.py:37-53`); the tables have none.

### 2. Some broken look.json files are not reported by key

`check` (`leafpeek/look/__init__.py:97-144`) checks that keys exist, and hex values. It does not check most types,
or that names are unique. Tried on 2026-12-16 against `check`, `build.css_text` and `build.tables_text`:

| Change to look.json | What happens now |
|---|---|
| two tones whose colours name each other | `check` raises RecursionError (`resolve`, line 92-93) |
| a `with_opacity` opacity written as text, `"0.9"` | `check` raises TypeError (line 124) |
| `sizes.border` with no `value`, or no `css` | `check` passes; CSS and tables raise a bare KeyError; importing `leafpeek.look` would too (`_size`, line 226) |
| `opacities.dimmed` with no `value` | `check` passes; bare KeyError later (line 235) |
| a step's web size `"12px"`, or tracking `"0.1em"` | `check` passes; ValueError "could not convert string to float" |
| a step's web size `"12"` (text that looks like a number) | accepted, and written out |
| a step's weight `"bold"`, or a corner's size `"5"` | accepted; `weight_name` (line 214) would fail when drawn |
| an extra strength `"3"` for `good` | accepted; `look.css` declares `--good-3` twice |
| a strength named `"x"` | `check` passes; ValueError "invalid literal for int()" |
| a colour with opacity named `canopy` | accepted; `--canopy` declared twice, and `look.colour("canopy")` returns the wrong one (line 166) |
| a corner whose `css` is `canopy`, or `leaf chip` (with a space) | accepted; a second or a broken CSS variable |
| a colour named `good-chip` | accepted; `--good-chip` declared twice |
| a colour's or step's `use` missing | `check` passes; the tables raise a bare KeyError |
| a tone's `mark` written as a number | `check` passes; the tables raise TypeError |
| `spacing` holding `true` | accepted (Python counts `true` as a number) |
| a face's `web` written as a number | accepted, and written into the CSS |

### 3. The mark test checks which colours appear, not where

`tests/test_look.py:149-154` checks that every colour in `mark.svg` is a look colour. Swapping canopy and vellum in
the `MARK` template (`leafpeek/look/build.py:30-31`) and running the command left all 90 tests passing, though the
leaf would then be light and the eye dark.

### 4. The command rewrites an installed copy

`main` (`leafpeek/look/build.py:164-187`) writes `look.css` and `mark.svg` beside its own file whatever that is.
Run from a copy of `leafpeek/` with no `docs/` or `web/` beside it, as an installed copy is, it rewrote both files,
skipped the tables and the library's copies, and exited with status 0. The bytes were identical, since an installed
`look.json` is the packaged one.

The web library's copies (added today) do not change this: outside a source tree there is no `web/library`, so they
are skipped (line 186-187).

## Goals

1. A test fails when the generator puts a value in the wrong column or row of `docs/look.md`, even after the command
   is run.
2. Every broken look.json in the table above is refused by `check` with a ValueError whose message starts
   `look.json: ` and names the key, as a dotted path. No other kind of error escapes `check`.
3. No CSS variable name is declared twice, and each is a valid name.
4. A test fails when the mark's colours change places, even after the command is run.
5. The command refuses to run outside a source tree, and writes nothing there.

## Non-goals

- Changing any value in look.json, or anything that is drawn. `look.css`, `mark.svg`, `docs/look.md`'s tables and the
  web library's copies stay byte for byte as they are.
- Refusing keys the look does not know (such as `about` at the top, or a future field). They stay allowed and ignored.
- The web library's own reader, `web/library/src/look/look.ts`. It reads only each tone's marks, and is lenient on
  purpose: it never throws (its comment, lines 1-2).
- A second theme. `check` keeps checking every theme under `themes`, as now; only `dark` is written out.
- Other generated files in the repository. The sweep found no other generator: only `leafpeek/look/build.py` writes
  files marked "generated … do not edit" (a search of `leafpeek/`, `tests/`, `docs/*.md` and `web/library/src`).
- Making `look.load` faster, or changing when it runs (on import, `leafpeek/look/__init__.py:160`).

## Design

### Decision 1: hand-written table rows

`tests/test_look.py` gains a list of whole table lines written by hand, as `DECLARATIONS` is for the CSS. Each must
appear, exactly, as one line of `docs/look.md`. They cover the columns most easily swapped:

```
| body | 12 / 16 | 14 / 1.45 | 400 | 0 | system | rows, cells |
| mono | 11.5 / 15 | 13 / 1.45 | 400 | 0 | mono | old rows, raw identifiers |
| display | none (web only) | 30 / 1.1 | 700 | −0.02em | system | a page's main heading |
| `good` | `#3E6A47`, `#ECE7D8` text | `#5EA56A`, `#17211E` text | `#7FD68A`, `#17211E` text |
| `bad` | `#FF7A66` | ✕ or ▲ for a price | `#FF7A66` | canopy (`#17211E`) | failed; a bad deal; a problem |
| chip | 5 / 1 | `--leaf-chip` | chips |
| hit-target | 20 | none | the smallest thing to click on the overlay, whatever the text size |
```

Reason: whole lines catch a swap in any column of those tables; `body` against `mono` catches a swap of size and
line too, since their values differ.

### Decision 2: `check` checks types, and reports by key

`check` checks every value the readers and the generator use. Each failure is a ValueError whose message starts
`look.json: ` and names the key as a dotted path (for example `look.json: themes.dark.with_opacity.glass.opacity is
"0.9", not a number`).

The rules:

- **A number** is a JSON number that is finite and not `true` or `false`. Text that looks like a number is not one.
- **Text** is a JSON string on one line, without `|`, since every text goes into a Markdown table cell.
- **Each object** the code walks is an object: each colour, tone, strength level, colour with opacity, opacity, face,
  step, a step's `overlay` and `web`, corner and size.
- **Colours**: `hex` as now; `use` is text.
- **Tones**: `colour`, `chip_fill` (where given) and `chip_text` resolve to a hex; `means` is text; `mark` and
  `price_mark`, where given, are text or `null`; `shows_age`, where given, is `true` or `false`.
- **Strengths**: exactly the tones `good` and `bad`, each with exactly the levels `"1"` and `"2"`. Level 3 is the
  tone's own colour, so a `"3"` is refused.
- **Colours with opacity**: `colour` resolves; `opacity` is a number from 0 to 1; `use` is text.
- **Opacities**: `value` is a number from 0 to 1; `use` is text.
- **Faces**: `web`, `mac` and `windows` are text.
- **Steps**: `face` names a face; `weight` is a whole number from 1 to 1000 (CSS's range); `overlay` is `null` or has
  `size` and `line`, numbers above 0; `web` has `size` and `line`, numbers above 0, and `tracking`, a number; `use`
  is text.
- **Spacing**: a list of numbers above 0.
- **Corners**: `large` and `small` are numbers, 0 or more; `css` is a CSS name; `use` is text.
- **Sizes**: `value` is a number, 0 or more; `css` is a CSS name or `null`; `use` is text.
- **A loop of names** (a tone whose colour names a tone that leads back to it) is refused, naming the key where the
  loop starts and the names in it. `resolve` keeps the names it has followed, so it never recurses without end.
- **A key written twice** in the JSON text (for example two `canopy` colours) is refused, naming it. Today the second
  silently wins. `load` and `build.main` read the file through one function that does this.

Reason: a ValueError naming the key is what the person editing the file needs. The checks are those the code relies
on, no more (see Non-goals for unknown keys).

### Decision 3: every CSS name is unique and valid

`check` works out every CSS variable name `look.css` would declare, from one function that `build.css_text` also
uses, so the two cannot differ. It refuses:

- a name that is not a CSS name: a lowercase letter, then lowercase letters, digits and hyphens;
- a name declared twice, naming both keys it comes from (for example `look.json: --canopy comes from both
  themes.dark.colours.canopy and themes.dark.with_opacity.canopy`).

Names come from colours, tones (and their `-chip` and `-chip-text`), strengths, colours with opacity, opacities,
corners' and sizes' `css`, spacing (`s1` …), the two faces (`face`, `mono`) and the steps (`type-…`).

Reason: the CSS and `look.colour` share one space of names (`look.colour` looks in colours with opacity first,
`leafpeek/look/__init__.py:166`), so a clash is wrong in both.

### Decision 4: the mark's colours by place

The mark test parses `mark.svg` and checks each shape's colours, written by hand as hex:

| Shape | Colour |
|---|---|
| the leaf (`path`) | fill canopy `#17211E`, stroke good `#7FD68A` |
| the eye's outer circle (radius 7.5) | fill vellum `#ECE7D8` |
| the eye's inner circle (radius 4.75) | fill canopy `#17211E` |
| the light in the eye (radius 2) | fill lantern `#9FB7FF` |

It also checks there are exactly these four shapes. Reason: these are the icon's colours (docs/brand/leafpeek-icon.svg);
a swap changes how the mark reads.

### Decision 5: the command refuses outside a source tree

A source tree is the folder two above `leafpeek/look/` holding both `pyproject.toml` and `docs/look.md`. Outside one,
`python -m leafpeek.look.build` writes nothing, prints on standard error that it runs only in a copy of the LeafPeek
repository and names the folder it looked in, and exits with status 2. This holds whatever options are given.

Inside a source tree it works as now, including the message when `--docs` or `--library` names a place that is not
there (`tests/test_look.py:112-119`).

Reason: refusing was chosen over only documenting that the output is identical. An installed `look.json` is never
the place to change the look, and rewriting an installed package's files, even with the same bytes, is never
needed. A refusal leaves nothing to reason about.

`docs/look.md` ("How to change the look", step 2), CONTRIBUTING.md and the build's docstring say the command runs
only in the repository.

## Acceptance criteria

Each is checked on the finished change, in the repository.

1. **Tables by hand.** `tests/test_look.py` holds the seven lines of Decision 1, and a test fails unless each is
   exactly one line of `docs/look.md`. In a scratch copy, swapping the overlay and web columns at
   `leafpeek/look/build.py:140` and running the command makes that test fail.
2. **Each broken file named by key.** For every row of the table in Problem section 2, a test writes the broken file
   and asserts that `look.load(path)` raises ValueError whose message starts `look.json: ` and contains the dotted
   key path (for the loop, both tone names; for a clash, both keys). One test per row, or one parametrised test with
   one case per row.
3. **Only ValueError.** No case in criterion 2 raises any other kind of error from `check`, and `build.css_text`
   and `build.tables_text` are never reached with a file `check` passed but they cannot write (each row is refused
   by `check` itself).
4. **A key twice.** A look.json text with `canopy` written twice under `colours` is refused by `look.load` and by
   `build.main`, naming `themes.dark.colours.canopy`.
5. **CSS names match.** A test asserts that the CSS names `check` works out for the real file are exactly the names
   declared in `look.css` (every `--name:` line), with none twice.
6. **Mark by place.** The mark test checks the four shapes of Decision 4 by their hex. In a scratch copy, swapping
   canopy and vellum in `MARK` and running the command makes it fail.
7. **Refused outside a source tree.** A test runs `build.main` with the source tree's place pointed at a temporary
   folder that has no `pyproject.toml` or `docs/look.md`. It exits with status 2, the message on standard error says
   it runs only in the repository, and no file is written anywhere (the temporary folder and the places passed are
   unchanged).
8. **Nothing drawn changes.** `git diff` of the change shows no change to `leafpeek/look/look.json`,
   `leafpeek/look/look.css`, `leafpeek/look/mark.svg`, `docs/look.md`'s generated tables or `web/library/look/`.
9. **The real file passes.** `.venv/bin/pytest` passes in full, and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
10. **Docs say it.** `docs/look.md`'s "How to change the look" and CONTRIBUTING.md say the command runs only in the
    repository.

## Risks

- **A rule refuses today's file.** Every rule above was compared by hand with today's look.json (all names fit the
  CSS-name rule; no number is text; strengths are exactly 1 and 2). A script run on 2026-12-16 confirmed the
  generated `look.css` declares 102 names, all unique and all valid, and that no text holds `|` or a line break.
  Criterion 9 checks it.
- **The CSS-name list and `css_text` drift.** Decision 3 makes them one function; criterion 5 checks the result.
- **The refusal stops a real use.** No script, test or document runs the command from an installed copy (a search
  for `look.build` found only `AGENTS.md`, `CONTRIBUTING.md`, `docs/look.md`, `tests/test_look.py` and the build
  itself). An editable install (`pip install -e`) points at the source tree, so it is not refused.
- **A broader `check` slows import.** It runs once, on a file of 70 lines; the cost is negligible. Assumption,
  not measured.

## Decided while building (2026-12-18)

- **An error shows the value as look.json writes it** (`"0.9"`, `true`), as Decision 2's example does. The plan's Python form
  (`'0.9'`, `True`) is not what the person sees in the file.
- **A loop of names is worded "leads to a loop of names".** The key named may only point at the loop, as a chip's text can; the
  names in the loop follow it.
- **A size's `css` that is empty text is refused.** Only `null` means the web has no variable for it.
- **One capability changes after all**: `tools/writes-stay-in-own-tree`, which was recorded after this spec. It said every command
  that rewrites LeafPeek's own files works on the running copy when started in no copy. The look's build now refuses there when
  the running copy is an installed one.

## QA plan

Nothing drawn changes, so there is little to try by hand. Everything here is also covered by automated tests.

1. In a copy of the repository made for this, change a colour's hex in `leafpeek/look/look.json` to `#zzz` and run the look's build
   from that copy's top folder. Expected: the last line names `themes.dark.colours.<name>.hex`, and no file changes.
2. Open the local web page. Expected: the plugin panels look as before.
