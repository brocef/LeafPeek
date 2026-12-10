# Spec: a huge number in overlay.json, or lists nested too deep in a file LeafPeek reads, no longer stop it

Part of the epic `2026-12-08-overlay-clean-up-…`. Found by plan review 1 of the huge-whole-number item
(`2026-12-09-settings-a-whole-number-too-large-for-a-float-…`, commit 17dedbd), whose spec defines the words used here.

Words used here. **Nesting** is a list inside a list (or a mapping inside a mapping, or either inside the other). Its
**depth** counts every list and mapping on the way down, the file's own top mapping included: `a: [[1]]` is 3 deep.
Python stops a function that calls itself too many times with **`RecursionError`**, which is not a `ValueError`
(checked: `issubclass(RecursionError, ValueError)` is `False`). Reading JSON and YAML, and writing YAML, all call
themselves once or more for each level of nesting. In YAML an **alias** (`*x`) names a value written earlier with an
**anchor** (`&x`), so a short file can hold a value nested far deeper than its brackets show, or one that holds itself.

## Capability changes

None. `host/settings` (`docs/capabilities/host/settings/description.md`) already promises "a damaged file, or a value it
cannot use, is reported and never stops it"; this item makes that true for two more kinds of damage. The overlay's
places, the items seen and the Progression Tracker's kept session have no capability text about damaged files.
Taxonomy: none new or changed.

## Problem

What exists now, from the code. Each failure below was reproduced with the virtual environment's Python 3.14.10 (scripts
in `/private/tmp/claude-501/s/838861347434/scratchpad/rd/`).

1. **`overlay.json`, a huge place (the request's item 1).** `Screen._read` (`leafpeek/host/screen.py:101-107`) calls
   `float(x)` on each stored place (`:105`); its `except` (`:106`) does not name `OverflowError`. A place of 401 digits
   raises it, and `_read` runs from the constructor (`:95`), so the overlay does not start (`leafpeek/tools/run.py:35`,
   and the remote overlay, `leafpeek/tools/overlay.py:34`). Checked: `Screen(send, file)` raises `OverflowError`.
2. **`overlay.json`, nested too deep.** Python's JSON reader raises `RecursionError` for nesting deeper than about
   58,000 with Python 3.14, which the virtual environment has (checked: 57,843 at the top of the stack; less deeper in it);
   with Python 3.11, which `pyproject.toml` also allows, about 1,000 (plan review 1). Neither `Screen._read` (`:106`) nor
   `old_values` (`screen.py:42-45`, catching `OSError, ValueError`) catches it. `old_values` runs from `build`
   (`run.py:33`) before the host exists, so `leafpeek run` stops. Checked with 200,000 `[`: both raise.
3. **A settings file nested too deep for PyYAML to read (the request's item 2).** `parse` (`leafpeek/host/settings.py:267-290`)
   catches `yaml.YAMLError` and `ValueError` around `yaml.safe_load`, not `RecursionError`. Checked: `a: ` followed by
   500 `[` raises it (490 is the deepest that reads, at the top of the stack). Every reader of a settings file goes
   through `parse`: `File.open`, `File.check`, `File._refresh` and `read_values` (the spec of 17dedbd, Problem item 4), so
   the core's file stops LeafPeek at start.
4. **Found by the sweep: a settings file that PyYAML reads but cannot write back.** PyYAML's writer needs more Python
   calls per level than its reader: `yaml.safe_dump` fails beyond about 330 levels (checked: 330 at the top of the stack;
   329 through `_line`), while `parse` reads up to 490. `render` (`settings.py:248-264`) writes each name that is not
   declared with `_line` (`:241-245`) and catches only `yaml.YAMLError` (`:262`). So `File.open` on a core file holding
   only `extra: ` and 400 `[` (missing settings make it write the file at once, `:343`) raises `RecursionError`
   (checked; 300 is fine). The same happens on any later write (`File.set` from a display).
   Through aliases the nesting has no limit from the reader at all: a chain `a0: &a0 []`, `a1: &a1 [*a0]`, … reads
   without any recursion, yet writing `a599` alone needs 600 levels (checked: `File.open` raises `RecursionError`).
5. **Found by the sweep: a value that holds itself.** `text_size: &x [*x]` reads as a list holding itself. `fit` refuses
   it, and `problem` (`settings.py:137-143`) writes it with `written` (`:42-44`, `json.dumps`), which raises
   `ValueError("Circular reference detected")`; nothing in `_take` or `File.open` catches it, so LeafPeek stops at start
   (checked). Under a name that is not declared it is harmless today (PyYAML writes it back with an anchor).
6. **Found by the sweep: a plugin's `plugin.yaml`.** `Manifest.read` (`leafpeek/host/plugins.py:64-77`) is called under
   `except Exception` (`:88`), so a `plugin.yaml` too deep to read leaves that plugin out, as it should. But a declaration
   that reads fine can still stop the host: `_declaration` writes a wrong default or type into its message with
   `written`, and a default reached through a chain of 60,000 aliases makes `json.dumps` raise `RecursionError`, which
   `declarations` (`:211`, `except ValueError`) lets out, and `Host._open_settings` (`leafpeek/host/host.py:75`) does not
   catch (checked). A default that holds itself gives Python's own words ("Circular reference detected") in the problem.
7. **Found by the sweep: the items seen (`seen.json`).** `Host.__init__` makes the engine with `learn=` the data folder's
   `items` (`host.py:57`), so `SeenItems` (`leafpeek/tables/seen.py:37-54`) reads `seen.json` at start. Its `except`
   (`:49`) names `ValueError, KeyError, TypeError` and the engine catches only `OSError`
   (`leafpeek/engine/loop.py:60-64`). Checked: a `seen.json` of 200,000 `[` raises `RecursionError` and LeafPeek stops.
8. **Found by the sweep: the Progression Tracker's kept session (`current.json`, plugin data).** `Tracker.open`
   (`leafpeek/plugins/progression_tracker/main.py:134-140`) catches `OSError, ValueError, KeyError, TypeError`, not
   `RecursionError`, so such a file ends that plugin at its start (not LeafPeek).

**The rest of the sweep** (every `json.load`, `yaml.safe_load`, `read_text` and `read_bytes` in `leafpeek/`; every
`float(` was swept by 17dedbd's spec):
- `overlay.json` places written as `"1e999"` or `"nan"` read as infinity or "not a number" without an error (checked:
  `Screen` builds); `_inside` (`screen.py:57-59`) keeps such a place on the picture once its size is known, and before
  that no place is used (`:237`). Not a failure.
- `old_values` compares a huge whole number with the size limits without making a float (`:50`): no `OverflowError`.
- A remote display's JSON (`leafpeek/host/process.py:61-66`) already turns `RecursionError` into `ValueError`; the web
  page reads at most 10,000 bytes (`leafpeek/host/web_page.py:101`), too few to nest past JSON's limit.
- The items and maps tables (`leafpeek/tables/items.py`, `maps.py`), the templates and `settings.yaml` ship with
  LeafPeek; no player or past run changes them.
- Recordings (`entries.jsonl`, `about.json`, `leafpeek/frames/recording.py:134-158`) are read only by the tools
  (`cutting`, `replay`, `info`, `moments`, `keeping`, `labelling`), never at LeafPeek's start; see Non-goals.

## Goals

1. `overlay.json` with a place too large for a float, or nested too deep to read, counts as damaged, as a file that is not
   JSON does today: the overlay starts with no saved places (`_read` gives `{}`), and the first start takes no values from
   it (`old_values` gives `{}`).
2. A settings file holding lists or mappings nested more than 100 deep, counted through aliases, is a file that cannot
   be read, with the reason `it has a value that cannot be read (lists or mappings nested more than 100 deep)`, whether
   PyYAML itself gave up (`RecursionError`, the owner's decision on the request's item 2) or the file read but would be
   nested too deep to write back. At start every value is its default and the file is kept; while running the last good
   values are kept; as for every file that cannot be read today.
3. A settings file holding a list or mapping that holds itself is a file that cannot be read, with the reason
   `it has a value that cannot be read (a list or mapping that holds itself)`.
4. A `plugin.yaml` declaration holding either is left out with a plain problem, as one holding a whole number of more
   than 4300 digits is now: `<owner>: the setting <name> is left out: it holds lists or mappings nested more than 100
   deep` or `… it holds a list or mapping that holds itself`. The plugin's other settings stay, and the host starts.
5. A `seen.json` nested too deep to read counts as damaged, as one that is not JSON does: kept as `seen-damaged.json`,
   and a new list begun.
6. A Progression Tracker `current.json` nested too deep to read counts as no kept session, as one that is not JSON does.

Why 100: no settings file LeafPeek makes or a player writes by hand comes near it (the deepest a setting can be is 1, a
name that is not declared a few), and it leaves room under the 330 levels PyYAML's writer manages at the top of the stack
for however deep in the stack the host writes. A fixed limit makes the outcome the same on every computer and in every
thread, which the point where `RecursionError` happens is not.

## Non-goals

- **A value made huge by repeated aliases** (`l1: [*l0, *l0]`, `l2: [*l1, *l1]`, …, 30 levels: a billion items once
  written out in full) in a declared setting's place. `problem` writes it out in full with `json.dumps`, which would run
  out of memory or take minutes at start. Its fix is a limit on the length of a problem's text, which 17dedbd's spec
  left out on purpose; a separate item (see Open question 2). This item only makes sure the new check itself does not
  walk such a value item by item (criterion 2).
- A damaged Market Analyzer database (`scans.sqlite3`; `sqlite3.connect` and `executescript` in
  `leafpeek/plugins/market_analyzer/store.py:35-37` raise `sqlite3.DatabaseError`, ending that plugin at its start). A
  different fix (keep the damaged file aside and begin a new one); a separate item.
- Values of the right shape but the wrong kind in `current.json` (`"seconds": "fast"`, `main.py:112-120`) or `seen.json`
  (a name whose entry is not a mapping), which fail later, while running. Checking each field is a different fix.
- Recordings' files read by the tools (`read_entries` catches only `json.JSONDecodeError`, `recording.py:139-144`).
  Written by LeafPeek, read by commands the owner runs, never at start.
- `leafpeek/frames/session.py`, left out by 17dedbd's spec for the same reason.

## Design

`leafpeek/host/settings.py`:
- `DEEPEST = 100`, with a comment giving the reason above.
- A new walk, `_shape(value) -> str | None`, beside `_too_long`: `None` when the value is fine; otherwise
  `"lists or mappings nested more than 100 deep"` or `"a list or mapping that holds itself"`. It walks dicts (names and
  values), lists, sets, tuples and frozensets without calling itself (a list of what is waiting, as `_too_long` does),
  depth first. It works out, for each container, the deepest chain of containers below it. It remembers each container
  it has finished, by `id`, with its depth, keeping a reference so that no id is reused during the walk (the defect
  review round 2 of 17dedbd found in `_too_long`), and never walks a finished container again: a value made of repeated
  aliases is walked once per distinct container, not once per path. A container met again while it is still being
  walked (on the way down to itself) holds itself. `_too_long` is left as it is and runs first, so every file and
  declaration refused today keeps its reason.
- `parse`: `except RecursionError` around `yaml.safe_load` returns `None` and
  `"it has a value that cannot be read (lists or mappings nested more than 100 deep)"`. After the `_too_long` check, a
  file for which `_shape(found)` is not `None` returns `None` and `f"it has a value that cannot be read ({reason})"`.
  Every caller already handles `None`.
- `_declaration`: after the `_too_long` check (`:155`), `if reason := _shape(dict(entry)): raise ValueError(f"it holds
  {reason}")`. `dict(entry)` counts as one level, so a default may be nested 99 deep.

`leafpeek/host/screen.py`: `_read`'s `except` (`:106`) adds `OverflowError` and `RecursionError`; `old_values`'s
(`:44`) adds `RecursionError`.

`leafpeek/tables/seen.py`: the damaged branch's `except` (`:49`) adds `RecursionError`.

`leafpeek/plugins/progression_tracker/main.py`: `Tracker.open`'s `except` (`:139`) adds `RecursionError`.

Nothing in `host.py`, `render` or `written` changes: once `parse` and `_declaration` refuse these values, nothing deeper
than 100 levels, and nothing that holds itself, reaches them from a file.

## Acceptance criteria

Each is a test that fails before the change and passes after it, except criterion 3, which guards the limit's other side
and passes before and after. Every test writes only in `tmp_path`, or writes nothing.

`NESTED` below is `"a: " + "[" * n + "]" * n + "\n"`; `n` brackets inside the top mapping make depth `n + 1`.
`TOO_DEEP` is `"it has a value that cannot be read (lists or mappings nested more than 100 deep)"`; `ITSELF` is
`"it has a value that cannot be read (a list or mapping that holds itself)"`.

1. In `tests/test_settings.py`, for each of these texts, `settings.parse(text.encode())` is `(None, TOO_DEEP)`, and the
   `plugin_file` helper's file holding it gives, from `open()`, exactly
   `[f"settings/plugins/tester.yaml cannot be read: {TOO_DEEP}; using the defaults"]`, with every value its default, the
   file's text unchanged, and `read_values` `{}`:
   - `NESTED` with `n = 100` (read today, depth 101);
   - `NESTED` with `n = 5000` (`RecursionError` from PyYAML today);
   - `"a: " + "{b: " * 100 + "1" + "}" * 100 + "\n"` (mappings);
   - an alias chain `a0: &a0 []` then `a{i}: &a{i} [*a{i-1}]` for `i` from 1 to 150 (each line shallow; `a150` is 152
     deep).
2. In `tests/test_settings.py`, repeated aliases 400 levels deep (`l0: &l0 [x]`, then `l{i}: &l{i} [*l{i-1}, *l{i-1}]`
   for `i` from 1 to 400): `parse` gives `(None, TOO_DEEP)` within 2 seconds (measured with `time.monotonic()` in the
   test). Today `parse` reads it and `open()` raises `RecursionError` while writing the file; a walk that visited every
   path would not finish.
3. (Guard.) In `tests/test_settings.py`, `NESTED` with `n = 99` (depth 100): `parse` gives the mapping and `""`, and the
   `plugin_file` helper's file holding it opens with `[]` and is written again with every setting and the line
   `a: ` followed by the 99-deep list kept under the "not a setting of this version" comment (check by reading the file
   back with `parse` and comparing `a`).
4. In `tests/test_settings.py`, for each of `"a: &x [*x]\n"`, `"a: &x {b: *x}\n"` and `"scale: &x [*x]\n"`:
   `parse` gives `(None, ITSELF)` and `open()` gives exactly
   `[f"settings/plugins/tester.yaml cannot be read: {ITSELF}; using the defaults"]` with every value its default. Today
   the first two read, and the third makes `open()` raise `ValueError`.
5. In `tests/test_settings.py`, with the file opened normally and then changed to the file's own text plus `NESTED`
   (`n = 400`) while running, the `check` that takes the change in (two checks a second apart, with `Clock`) returns
   exactly `({}, [f"settings/plugins/tester.yaml cannot be read: {TOO_DEEP}; keeping the values it had"])`, and a
   following `file.set("shown_rows", 3)` raises nothing and keeps the refused file beside it as
   `tester.broken-<time>.yaml`.
6. In `tests/test_host_settings.py`, the reproduction: with `settings/core.yaml` holding `NESTED` (`n = 400`),
   `make(tmp_path, local=True)` builds the host, and `view()["notice"]` contains
   `f"settings/core.yaml cannot be read: {TOO_DEEP}; using the defaults"`. The same with `"text_size: &x [*x]\n"` and
   `ITSELF`. Today `make` raises `RecursionError` and `ValueError`.
7. In `tests/test_settings.py`, `declarations` over `GOOD` with `scale`'s default replaced, one at a time, by: a list
   nested 100 deep (made in Python with a loop, depth 101 with the declaration), a list nested 60,000 deep (the same),
   and a list that holds itself (`x = []; x.append(x)`): only `scale` is left out, the other three are kept, and the one
   problem is `"tester: the setting scale is left out: it holds lists or mappings nested more than 100 deep"` (the first
   two) or `"… it holds a list or mapping that holds itself"` (the third). Today the first gives a problem quoting the
   list, the second raises `RecursionError`, the third quotes "Circular reference detected".
8. In `tests/test_host.py`, `test_a_damaged_file_of_places_is_ignored` gains two cases: a place of 401 digits
   (`'{"places": {"1366x768": {"One": [1' + "0" * 400 + ', 1]}}}'`) and `'{"places": ' + "[" * 200_000 + "]" * 200_000 +
   "}"`. The overlay is built and draws its plugin. Today the first raises `OverflowError`, the second `RecursionError`.
9. In `tests/test_run.py`, `old_values` of an `overlay.json` holding `"[" * 200_000 + "]" * 200_000` is `{}`. Today it
   raises `RecursionError`.
10. In `tests/test_items.py`, a `seen.json` holding `"[" * 200_000 + "]" * 200_000`: `SeenItems(tmp_path)` is built, a
    name added and saved can be read back by a new `SeenItems`, and `seen-damaged.json` exists (as
    `test_a_damaged_list_is_kept_and_a_new_one_begun`, `:73-78`). Today it raises `RecursionError`.
11. In `tests/test_progression_tracker.py`, a `current.json` holding `"[" * 200_000 + "]" * 200_000`: `Player(tmp_path)`
    is built, its tracker's `notice` does not contain "kept from before", and its `session` is `None`. Today it raises `RecursionError`.
12. `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` is clean.

## Risks

- **A file accepted today is refused.** Only one nested more than 100 deep or holding itself. None of LeafPeek's own
  files can be (`render` writes one line per setting); criterion 3 pins that 100 levels still read and write.
- **The limit and Python's own must not be mixed up in the tests.** Criteria 1, 5 and 6 use depths between 101 and 489,
  which PyYAML reads, so they test the new walk; only `n = 5000` tests the `RecursionError` path. 200,000 brackets for
  JSON is more than three times the deepest JSON read at the top of the stack with Python 3.14, and far more with 3.11, so it
  fails at any stack depth with either.
- **The new walk is slow on a value made of repeated aliases.** Only if it walks a finished container again;
  criterion 2 would then not finish in time.
- **`RecursionError` caught too widely.** Each new `except` wraps only the reading of one file
  (`json.loads` or `yaml.safe_load` and what directly follows), never a call into other code, so a defect elsewhere
  that recurses too far is not hidden.

## Open questions

1. **Refuse a settings file holding a value that holds itself (Goal 3), though the request names only nesting?**
   Recommended: yes. It is the same walk, the same message route, and it stops LeafPeek today when the value is in a
   declared setting's place (Problem item 5). Refusing it also where it is harmless (under a name that is not declared)
   keeps one plain rule. If no: drop Goal 3, the `holds itself` part of the walk and criterion 4, and file item 5 alone.
2. **Fix the repeated-alias case (Non-goals, first bullet) here?** Recommended: no, a separate item. It is a hang and a
   memory problem rather than an error, and the fix is a limit on how long a problem's text can be, which touches every
   message `problem` makes. The walk added here could count items as well, but choosing that limit is its own decision.
