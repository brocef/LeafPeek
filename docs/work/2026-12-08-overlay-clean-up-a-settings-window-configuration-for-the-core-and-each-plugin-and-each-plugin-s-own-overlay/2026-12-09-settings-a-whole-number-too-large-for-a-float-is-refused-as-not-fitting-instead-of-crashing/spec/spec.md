# Spec: a whole number too large for a float is refused as not fitting, instead of crashing

Part of the epic `2026-12-08-overlay-clean-up-…`. Found by plan review 1 of the "keep a number exactly" item.

Words used here. A **float** is Python's kind of number with a fractional part; the largest one is about 1.8 × 10^308
(`sys.float_info.max`). Python's **whole numbers** (`int`) have no largest value, and YAML and JSON both read a long run
of digits as one. Turning a whole number larger than the largest float into a float (`float(n)`, or `math.isfinite(n)`,
which does the same first) raises `OverflowError`. `OverflowError` is **not** a kind of `ValueError` in Python, so code
that catches only `ValueError` lets it through (checked: `issubclass(OverflowError, ValueError)` is `False`).

## Capability changes

None. `host/settings` (`docs/capabilities/host/settings/description.md`) already promises that "a value it cannot use is
reported and never stops it"; this item makes that true for one more value. Taxonomy: none new or changed.

## Problem

What exists now, from the code (`leafpeek/host/settings.py` unless named):

1. **`Setting.fit` raises for a `number` setting** (`:61-76`). For a `number` it calls `math.isfinite(value)` (`:70`) and
   then `float(value)` (`:73`) on a whole number. Checked with the virtual environment's Python:
   `Setting("x", "number", 1.0, "d", 0.6, 2.5).fit(10**400)` raises `OverflowError`. An `integer` setting does not
   (`:67-69` never makes a float; `fit(10**400)` on one from 0 to 30 returns `(False, None)`).
2. **`_declaration` raises for a limit of either kind, and for a `number`'s default** (`:106-151`). It calls
   `math.isfinite(value)` on a minimum or maximum (`:135`) for `integer` and `number` alike, and checks the default with
   `fit` (`:148`). `declarations` catches only `ValueError` (`:162-165`). Checked: `declarations({"a": {"type": kind,
   "default": 1, "maximum": 10**400, "description": "d"}}, "t")` raises `OverflowError` for both kinds, and so does a
   `number` whose default is `10**400`.
3. What that does where the value comes from:
   - **The core's file at start.** `Host.__init__` calls `_open_settings` (`leafpeek/host/host.py:52`), which opens every
     file (`host.py:79-80`) with no guard; `File.open` reaches `fit` through `_take` (`:331`, `:338`). LeafPeek does not
     start. Reproduction: `/private/tmp/claude-501/s/838861347434/scratchpad/ov/core.yaml`, `text_size: 1` followed by
     400 zeros.
   - **A file changed while running.** `File.check` (`:291`) reaches `fit` the same way; the error ends the step inside
     `_run`'s catch-all (`host.py:178-185`) and is logged as "the host failed", without naming the setting.
   - **A plugin's `plugin.yaml`.** `_open_settings` calls `declarations` (`host.py:75`), which lets the error out (item 2),
     so the host does not start.
   - **A display.** `Host.send` checks a `setting` message with `_check_setting` (`host.py:162-171`), which calls `fit`
     (`host.py:170`) and so raises `OverflowError` where its callers expect `ValueError`: the web page's handler catches
     `(ValueError, TypeError)` (`leafpeek/host/web_page.py:101-103`), and a remote display's `handle` catches `ValueError`
     (`leafpeek/host/process.py:98-99`). Neither answers "refused" as it does for every other wrong value.

4. **Found by the sweep below: a value YAML cannot build stops `parse` the same way.** `parse` (`:220-236`) catches only
   `yaml.YAMLError` around `yaml.safe_load` (`:226-231`). PyYAML builds some values with Python calls that raise
   `ValueError`, which is not a `YAMLError`. Checked: `parse(b"a: 2024-02-30")` raises `ValueError` ("day 30 must be in
   range 1..29 …"; YAML reads `2024-02-30` as a date), and so does a whole number of more than 4300 digits ("Exceeds the
   limit (4300 digits) …"; Python's `sys.int_info.default_max_str_digits`, checked). Every reader of a settings file goes
   through `parse`: `File.open` (`:284`), `File.check` (`:311`), `File._refresh` (`:365`, before a change from a display is written), and `read_values` (`:239-245`, which
   `leafpeek/frames/data.py:45-47` calls at start for the data folder). So `capture_delay: 2024-02-30` in the core's file
   stops LeafPeek from starting, exactly as the 400-digit number does. This is not in the request; see Open question 2.

**Sweep for the same defect elsewhere.** Every `math.isfinite` and `float(` in `leafpeek/` was looked at
(`grep -rn "isfinite\|float(" leafpeek/`):
- `settings.py:188-190` (`_short`) acts only on values that are already floats: no whole number reaches it.
- `plugins.py:184` (`_sound`, a part of a plugin's drawing) can raise on a plugin's 400-digit number, but `Drawing.of`
  turns every error that is not `Wrong` into `Wrong` (`plugins.py:129-132`), so the drawing is refused as it should be.
- `process.py:55-56` (`_finite`) parses JSON text that has a decimal point or exponent, which is never a Python whole
  number; `float("1e400")` gives infinity, which it refuses.
- `screen.py:50-51` compares the old `overlay.json`'s text size with its limits before turning it into a float, so a
  huge one is dropped.
- `leafpeek/frames/session.py:70-73` turns a recording session file's `rate` and `duration` into floats with no guard.
  Those files are written by the project for recording sessions, not by players, and a wrong one already stops with an
  unhandled error for other reasons (`float("fast")`). Left out of this item on purpose; see Non-goals.
- Every `yaml.safe_load` and `json.loads` in `leafpeek/` was looked at too (`grep -rn "safe_load\|json.loads" leafpeek/`).
  Apart from `parse` (item 4), each either catches every `Exception` (`Manifest.read` through `find`,
  `plugins.py:87-88`; a plugin's message, `plugins.py:286-289`), catches `ValueError` (`screen.py:43-45`;
  `process.py:64`, whose caller catches `ValueError`), or reads a file that ships with LeafPeek (`settings.yaml`, the
  tables and templates).
- The other `float(` calls convert numbers LeafPeek measured itself (pixels, scores, window sizes), never a value a
  person typed.

## Goals

1. A `number` setting refuses any whole number too large (or too far below zero) for a float, the same way it refuses
   infinity: `fit` returns `(False, None)`.
2. A declaration whose `number` default, or whose `number` minimum or maximum, is such a whole number is left out with a
   problem, as every other broken declaration is, and the owner's other settings stay.
3. A whole-number (`integer`) setting's minimum or maximum is checked without making a float, so any whole number is
   accepted as its limit, as `fit` already accepts any whole number as its value.
4. As a result, at every place listed in Problem item 3, such a value is reported as not fitting and replaced by the
   default (in a file), or refused with `ValueError` (from a display), and LeafPeek keeps running.

5. A settings file holding a value that YAML cannot build (an impossible date, a whole number of more than 4300 digits)
   counts as a file that cannot be read, exactly as a file with a YAML mistake does today: at start every value is its
   default and the file is kept as it was; while running the last good values are kept; and the problem says why.

## Non-goals

- `leafpeek/frames/session.py`'s unguarded conversions (Problem, sweep). They belong to the recording tool, whose
  files the project writes; a separate item if anyone wants one.
- Shortening the problem text. The problem quotes the value as the player wrote it (`problem`, `:97-103`), so a
  400-digit value gives a 400-digit-long line in the notice and the log. That is true today of any long wrong value
  (a long text in a number's place) and is not changed here.
- Whole-number (`integer`) settings with values beyond what a browser can hold exactly (above 2^53). Not a crash, and
  not asked for.
- The overlay's own settings window: it sends only values it makes itself (`screen.py:140`, `:223`).

## Design

One helper in `settings.py`, used by both places that need a float from a value that may be a whole number:

- `_float(value)` returns `float(value)` when that succeeds and is finite, and `None` when it raises `OverflowError` or
  gives infinity or "not a number". It is called only with an `int` or a `float` (never `True` or `False`; the callers
  check `type(...)` first, as they do now).
- `Setting.fit`, `number` branch: a value whose type is `int` or `float` and for which `_float` gives `None` does not fit;
  otherwise the value used is `_float(value)`. The order of checks and every other branch are unchanged, so every value
  that fits today fits with the same result.
- `_declaration`, limits: for an `integer` setting the type check alone decides (an `int` is always a finite whole
  number); for a `number` setting the limit must be an `int` or `float` for which `_float` is not `None`. The message for
  a limit refused this way is the one infinity already gets: `its maximum must be a number` (or `minimum`). The limit is
  kept as written (a whole number stays a whole number), as now.
- A `number` default that is too large needs no new code: `_declaration` already checks the default with `fit` (`:148`)
  and raises `ValueError("its default … is not a number …")` when it does not fit.
- `parse`: a `ValueError` from `yaml.safe_load` is answered like a `yaml.YAMLError`, with `None` and the reason
  `f"it has a value that cannot be read ({error})"`. Every caller already handles `None` (`:285-287`, `:312-314`, `:365`,
  `read_values`).

Nothing in `host.py`, `web_page.py` or `process.py` changes: once `fit` and `_declaration` stop raising `OverflowError`,
every caller already handles the result.

## Acceptance criteria

Each is a test that fails (with `OverflowError`, or an assertion) before the change and passes after it. `BIG` is
`10**400`, a whole number of 401 digits.

1. In `tests/test_settings.py`, for the `scale` setting of `GOOD` (a `number` of at least 0.5): `fit(BIG)` and
   `fit(-BIG)` both return `(False, None)`. For a `number` setting with no limits, `fit(10**300)` returns `(True, 1e300)`
   with type `float` (a large whole number that a float can hold still fits).
2. In `tests/test_settings.py`, `declarations` over `GOOD` with `scale` changed in one way at a time leaves out only
   `scale`, keeps the other three, and returns one problem naming `tester` and `scale`, for each of:
   default `BIG` (problem contains `its default`), minimum `-BIG` (contains `its minimum must be a number`),
   maximum `BIG` (contains `its maximum must be a number`).
3. In `tests/test_settings.py`, a declaration of an `integer` setting with minimum 1 and maximum `BIG` is kept with no
   problem, its `allowed()` is `f"a whole number from 1 to {BIG}"`, and its `fit(BIG)` is `(True, BIG)`.
4. In `tests/test_settings.py`, a plugin file (the `plugin_file` helper) holding `scale: ` followed by `BIG`'s digits:
   `open()` returns exactly one problem, which is
   `f"settings/plugins/tester.yaml: scale must be a number of at least 0.5, not {BIG}; using 1.5"`, and
   `values["scale"]` is `1.5`.
5. In `tests/test_settings.py`, with the file opened normally and then changed to `scale: <BIG>` while running: the
   `check` that takes the change in (two checks a second apart, `Clock` as the other tests) returns exactly
   `({}, [<the problem of criterion 4>])`, raises nothing, and `values["scale"]` stays `1.5`.
6. In `tests/test_host_settings.py`, the reproduction: with `settings/core.yaml` holding `text_size: ` followed by `BIG`'s
   digits, `make(tmp_path, local=True)` builds the host; `view()["settings"]["text_size"]` is `1.0`; and `view()["notice"]`
   contains `f"settings/core.yaml: text_size must be a number from 0.6 to 2.5, not {BIG}; using 1.0"` (the default is declared as `1` and kept as the float `1.0`; `written(1.0)` is `1.0`, checked).
7. In `tests/test_host_settings.py`, `host.send({"type": "setting", "owner": "settings", "name": "scale", "value": BIG})`
   raises `ValueError` (so the web page answers 400 and a remote display gets an `E` message, as for other wrong values).
   The host need not be started: `send` checks before it queues anything.
8. In `tests/test_settings.py`, for each of `b"lookback_days: 2024-02-30\n"` and `b"lookback_days: 1"` followed by 4301
   zeros: `parse` returns `None` and a reason that starts with `it has a value that cannot be read (`; and the
   `plugin_file` helper's file holding that text gives, from `open()`, exactly one problem, which starts with
   `settings/plugins/tester.yaml cannot be read: it has a value that cannot be read (` and ends with `; using the
   defaults`, with every value its default. `read_values` on such a file returns `{}`.
9. `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` is clean.
10. (After review 1.) A whole number with more digits than Python writes out (4300), written in hexadecimal, binary,
   octal, base 60 or decimal, anywhere in a settings file (a setting's value, a name that is not declared, inside a list,
   or as a name) makes the file one that cannot be read, with the reason `it has a value that cannot be read (a whole
   number of more than 4300 digits)`, for the core's file at start and while running, and for an `integer` setting as for
   a `number`. In a `plugin.yaml`'s `settings:`, such a number anywhere in one declaration (its default, a limit, its
   type, a key) leaves out only that setting, with the problem `<owner>: the setting <name> is left out: it holds a whole
   number of more than 4300 digits`; as a setting's name, `<owner>: a setting is left out: its name is a whole number of
   more than 4300 digits`. Tests in `tests/test_settings.py` and `tests/test_host_settings.py`.

## Risks

- **A value that fits today stops fitting.** Only if `_float` refused something `math.isfinite` plus `float` accepted.
  They agree on every `float` and on every `int` that a float can hold; criterion 1's `10**300` and the existing
  `test_values_that_fit` cover it.
- **The two limits must not be mixed up in the tests.** A number of more than 4300 digits never reaches `fit`: `parse`
  refuses the whole file first (criterion 8, and, after review 1, criterion 10). `BIG`, 401 digits, is well under that
  limit, so criteria 4 to 6 do reach `fit`. A test that used a longer number for those criteria would pass for the wrong
  reason.
- **Corrected after review 1.** This section first said that Python's 4300-digit limit alone stops such a number at
  `parse`. That holds only for a number written in decimal digits: Python's limit is on turning decimal text into a
  whole number, and PyYAML reads hexadecimal (`0x…`), binary (`0b…`), octal (`0…`) and base 60 (`1:59:…`) by
  arithmetic, with no limit. Such a number arrives, and `str`, `json.dumps` and PyYAML's own writer then fail on it
  (`written`, `_number`, `render`). `parse` now looks through everything it read and refuses the file when any whole
  number in it, wherever it is, has more digits than Python will write; `_declaration` does the same for one setting of
  a `plugin.yaml` (criterion 10).

## Open questions

1. **Should an `integer` setting's limit beyond the float range be refused too, as the request's wording ("in `fit` and
   `_declaration`") could be read?** Recommended: no. An `integer` setting never makes a float, and `fit` already
   accepts any whole number as its value; refusing the same number as its limit would be the odd one out. Criterion 3
   pins this.
2. **Should `parse`'s `ValueError` (Problem item 4, Goal 5, criterion 8) be fixed here, though the request does not name
   it?** Recommended: yes. It is the same failure (a value in a settings file stops LeafPeek from starting, or ends a
   step of the host), found by this item's required sweep, in the same file and the same test file, and it is one
   `except` clause. If the answer is no, drop Goal 5, the `parse` bullet of Design and criterion 8, and file it as its
   own item.
