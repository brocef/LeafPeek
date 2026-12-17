# Plan: the view's additions for the web app

Child 2 of "The web app and its UI parts, served on the player's computer". Written 2026-12-16 at the plan stage, after the
spec was accepted with one change (comment 2026-12-16T22:08:03Z). Code read on `main` at commit `92d0d572`.

The spec (`../spec/spec.md` of this item) is the contract, as changed by "The change to the spec" below. It is built in a
Git worktree of its own, alone. Child 3 builds on it next.

## The change to the spec

The orchestrator accepted the spec with one change: **a brief capture failure must not end a run of pictures.** This plan
carries it out. It replaces three parts of the spec.

- The non-goal "A grace period for brief capture failures" is dropped: this child handles them.
- The risk "A brief capture failure shows as 'no picture'" is dropped: it no longer happens.
- Criterion 4 is restated, and criteria 20 and 21 are added (below, "Acceptance criteria this plan adds").

### The rule

A **brief failure** is an observation without a picture whose reason is `timed_out` or `failed`. These are the two
reasons the engine's own notice ("No pictures of the game are arriving…", `_explain` in `leafpeek/engine/loop.py`)
waits on. They become one named set in `loop.py`, `BRIEF`, used by `_explain` and by the new code, so they cannot drift.

After each observation, `reading` is set like this:

- **A picture:** `reading`, no reason, and `per_second` as the spec says. A run of pictures goes on, or one starts.
- **A brief failure before the notice is due:** `reading` is left exactly as it was. The run goes on; `per_second` keeps
  its value; a state of `waiting` stays `waiting`.
- **A brief failure once the notice is due:** `no_picture`, its reason, `per_second` `None`. The run ends.
- **Any other observation without a picture** (`window_gone`, `minimized`, `off_screen`, `permission_missing`,
  `stream_lost`, or no reason at all): `no_picture`, its reason, `None`, at once. The run ends. These are not brief.

**"The notice is due"** means exactly what `_explain` tests: `seen.time - self._failing >= FAILING`, where `_failing` is
when the brief failures began (the first since the last picture, or since the last observation of another kind). The code
reads `_failing` after `_explain` has run for this observation, so it uses the notice's own clock and its constant,
`FAILING` (3 seconds), never a second number.

### Why the notice's clock, not the last picture's

The comment says a run ends "when no picture has arrived for as long as the engine's notice waits", so that the page and
the notice agree. Counting from the last picture and counting from the first failure differ by one gap between pictures
(a quarter of a second on the Mac). Counting from the first failure, as the notice does, makes them agree exactly: the
observation that makes the notice is the one that turns `reading` to `no_picture`. The orchestrator may prefer the
literal reading; see "For the orchestrator".

## Decisions made in this plan

1. **The record is `ReadingStatus`**, a frozen dataclass with `state`, `reason` and `per_second`, in a new module
   `leafpeek/engine/reading_status.py`. Not `Reading`, which `leafpeek.extend` already uses (spec, "The engine").
2. **The counting is a small class of its own, `PictureRate`,** in the same module. It holds the run's first picture's
   time and a `collections.deque` of the run's picture times within the last 5 seconds. `picture(time)` adds one and
   answers `per_second`; `end()` ends the run. The engine decides when a run ends (the rule above); `PictureRate` only
   counts. This keeps `loop.py` to a few lines and lets the counting be read on its own.
3. **`reading` is set where the values are set,** in `Engine.process`, right after the line that sets
   `self.state._values` and `self.state._areas`. Everything before it that can raise has run, so an observation whose
   handling raises changes neither `reading` nor the run (spec, "When it changes").
4. **`PictureRate` is told about a picture only there too,** so a picture whose handling raised is not counted.
5. **The view's declarations are built at each `view()`,** from `self._files`, not kept from the start. They are about 30
   small dictionaries; building them fresh means a caller that changes the view it was given cannot change the next one.
6. **`own_page` is worked out at each `view()`,** with `Host.page(name) != PANEL`, so the view and `/plugins/<name>` can
   never disagree. It costs one look at the disk per plugin per view.
7. **`/send` reads the body and calls the host in two separate steps** (spec, "`/send`'s answer"). The reading step also
   refuses a `Content-Length` that is not plain ASCII digits (`"５"`, `"+5"` and `" 5"` are refused, though `int()` takes
   them), and catches `RecursionError` as well as `ValueError`, in case a Python other than 3.14 stops on a deeply nested
   body. The host step answers the `ValueError`'s text; a `TypeError` or `RecursionError` from the host (none is expected)
   answers the general sentence, never Python's own text.
8. **The reason is encoded with `"utf-8", "backslashreplace"`,** so a reason holding half a letter (a lone surrogate, from
   a `\ud800` in the JSON) still answers instead of failing. For every other text that is exactly UTF-8.
9. **Where the tests go.** The engine's `reading` goes in a new file, `tests/test_reading_status.py`, so that review can
   read it whole. The view's declarations and plugin settings go in `tests/test_host_settings.py`, which already has the
   helpers for test plugins with settings (`make`, `declared`, `entry`). `reading` and `own_page` in the view go in
   `tests/test_host.py`. `/send` goes in `tests/test_web_page.py`.
10. **Pictures in the engine tests are small blank pictures** (`np.zeros((48, 64, 3), np.uint8)` with a `GameWindow` of
    that size), handled by `Engine.process` in about 0.1 ms each, so 100 pictures cost nothing. Times are written as
    `i / n`, never `i * (1 / n)`, so that 6.0 is exactly 6.0.

## Step 1. `data_folder`'s description

**Changes:**

- `leafpeek/host/settings.yaml`: `data_folder`'s description becomes exactly "Folder for recordings and other collected
  data; empty means the LeafPeek folder. Nothing already there moves. On Windows, write it with / between folders."
  (still written with `>-` over two lines).
- `tests/test_host_settings.py`, `test_files_are_made_with_the_defaults` (line 100): the comment above `data_folder: ''`
  contains "On Windows, write it with / between folders." and not "double quotes".
- `tests/test_settings.py`, `test_the_core_s_file_warns_about_windows_paths_and_says_what_applies_later` (line 191): the
  same two checks in place of `"double quotes" in comment`. Add a check that
  `settings.core_setting("data_folder").description` equals the sentence above, and holds neither "double quotes" nor
  "single quotes".

**Done when:** spec criterion 17 passes; `.venv/bin/pytest tests/test_settings.py tests/test_host_settings.py` passes.

## Step 2. One setting's declaration as JSON

**Changes:**

- `leafpeek/host/settings.py`: a function `declaration(setting: Setting) -> dict[str, Any]` beside `Setting`, giving
  exactly `name`, `type`, `default`, `description`, `minimum`, `maximum`, `restart`, in that order. `local` is left out.
  Limits are `None` when there are none.
- `tests/test_settings.py`: a test that the declaration of each of the core's settings
  (`settings.core_declarations()[0]`) has exactly those seven keys, that `json.dumps(..., allow_nan=False)` takes it, and
  that `capture_delay`'s is `{"name": "capture_delay", "type": "integer", "default": 0, "description": <its description>,
  "minimum": 0, "maximum": 30, "restart": False}`.

**Done when:** the new test passes, and nothing else changed.

## Step 3. The engine's `reading` (riskiest; isolated)

This touches the engine's handling of every observation, so it comes alone, with its tests in the same step, before
the view uses it.

**Changes:**

- New `leafpeek/engine/reading_status.py`, about 50 lines:
  - `COUNTED = 5.0`, the seconds over which pictures are counted.
  - `ReadingStatus` (frozen dataclass: `state: str`, `reason: CaptureReason | None`, `per_second: int | None`), and
    `WAITING = ReadingStatus("waiting", None, None)`.
  - `PictureRate`: `picture(time) -> int | None` adds a picture to the run (starting one if none is going), drops times
    not above `time - COUNTED` from the left, and answers `(count + 2) // 5`, or `None` while
    `time - first < COUNTED`. `end()` ends the run (clears the deque and the first time).
- `leafpeek/engine/loop.py`:
  - `BRIEF = frozenset({CaptureReason.TIMED_OUT, CaptureReason.FAILED})` beside `FAILING`, with a comment saying the
    notice and `reading` both use it. `_explain`'s first line tests `seen.reason not in BRIEF`.
  - `StateView.__init__` sets `self.reading: ReadingStatus = WAITING`.
  - `Engine.__init__` makes `self._rate = PictureRate()`.
  - In `process`, right after `self.state._values, self.state._areas = ...`, one call: `self.state.reading =
    self._reading_after(seen)`. A new method `_reading_after(seen)` carries out "The rule": a picture gives
    `ReadingStatus("reading", None, self._rate.picture(seen.time))`; a brief failure with
    `seen.time - self._failing < FAILING` gives the current `self.state.reading` back; anything else calls
    `self._rate.end()` and gives `ReadingStatus("no_picture", seen.reason, None)`.
  - The whole record is replaced in one assignment, so another thread always sees one consistent record.
- New `tests/test_reading_status.py`: criteria 1 to 4 (as restated), 6's second half, 20 and 21, through
  `Engine.process` with small pictures (Decision 10). Also: an observation whose handling raises (a `monkeypatch` making
  `GameState.observe` raise once) leaves `reading` equal to what it was, and the next picture's `per_second` counts as
  if the failed one never came.

**Done when:** `.venv/bin/pytest tests/test_reading_status.py tests/test_engine.py` passes, then the whole suite; in
particular `test_pictures_that_keep_failing_are_explained_once` still passes unchanged, which shows `_explain` behaves as
before with `BRIEF`.

## Step 4. The view's four keys

**Changes:**

- `leafpeek/host/host.py`, `view()`:
  - `"reading"`: from `self.engine.state.reading`, read once, as `{"state": r.state, "reason": r.reason.value if
    r.reason is not None else None, "per_second": r.per_second}`.
  - `"declarations"`: a new method `_declarations()` builds `{"core": [...], <each plugin, in the order of
    self._plugins.all>: [...]}` with `declared.declaration(s)` for each `s` in `self._files[owner].settings`. The
    core's `font_set` entry gains `"choices": list(CHOICES)` (`CHOICES` is already imported in `host.py`). Since
    `self._files` already leaves out `local` settings on a host that is not local, and gives each plugin `started` and
    `shown` first (`for_plugin`), nothing else is filtered.
  - Each plugin's entry reads `values = self._values[name]` once, and gains `"settings": dict(values)` and
    `"own_page": self.page(name) != PANEL`, placed after `shown` and before `**p.drawing.to_json()`. `started` and
    `shown` are taken from the same `values`, so the three always agree.
  - Every key the view has today keeps its expression.
- `leafpeek/host/host.py`, `_check_setting` (implement round 2, from review round 1): after `setting.fit`, a value for the
  core's `font_set` outside `CHOICES` raises `ValueError` "core's font_set must be auto, crossover or windows, not ...". The
  words "auto, crossover or windows" are built once, as `FONT_SET_CHOICES` beside `font_set_of`, which uses them too
  (implement round 3, from review round 2).
- `tests/test_host.py`: criteria 5, 6's first half, 12 and 13:
  - `reading` in the view, with a host on a `PushInput` whose engine is given observations by `host.engine.process(...)`
    directly, so no thread and no real time is involved.
  - `own_page` for the three bundled plugins and for two plugins made in `tmp_path`, one with `web/index.html` (as
    `test_a_plugin_can_bring_its_own_page` makes one) and one without.
  - The view's keys are exactly today's plus `reading` and `declarations`; a plugin entry's keys are exactly today's plus
    `settings` and `own_page`.
- `tests/test_host_settings.py`: criteria 7 to 11, using `make`, `declared`, `entry` and the `settings` test plugin.
  For criterion 10's `local` setting, a plugin folder written in `tmp_path` whose `plugin.yaml` declares one setting with
  `local: true`. Criterion 11's change goes through `host.send` on a started host and is waited for with `until`.

**Done when:** these tests pass, the whole suite passes (including `tests/test_host.py:498`, `tests/test_web_page.py:25`
and `tests/test_host_process.py:225` unchanged), and `json.dumps(host.view(), allow_nan=False)` works for a local host
with the bundled plugins.

## Step 5. `/send` answers with the reason

**Changes:**

- `leafpeek/host/web_page.py`, `Handler` only:
  - `UNDERSTOOD = "Not a message LeafPeek understands."` at module level.
  - A method `_message()` that answers the parsed body, or a sentinel `_UNREADABLE` (not `None`, since `null` is valid
    JSON). It refuses, without reading, a missing `Content-Length` or one that is not `str.isascii()` and `str.isdigit()`
    (so below 0 is refused), or one above 10,000 (implement round 2), or one written with more than five digits, checked
    before `int()` sees it, since `int()` raises on more than 4300 digits (implement round 3); otherwise reads `int(length)`
    bytes and `json.loads` them, catching
    `ValueError` (which covers `JSONDecodeError` and `UnicodeDecodeError`) and `RecursionError`.
  - `do_POST`: the `Host` and `Origin` checks stay first and unchanged. Then `_message()`; `_UNREADABLE` answers 400 with
    `UNDERSTOOD`. Then `host.send(message)`: a `ValueError` answers 400 with `str(error)` (Decision 8); a `TypeError`
    or `RecursionError` answers 400 with `UNDERSTOOD`; otherwise 204. All 400s go through `_answer`, which already sends
    `text/plain; charset=utf-8`.
  - `PAGE`, `do_GET`, `listen`, `start` and `serve` do not change.
- `tests/test_web_page.py`: criteria 14, 15 and 16, each against a server made with `web_page.listen(0)` and
  `web_page.start` for a host made with `local=True`:
  - Criterion 14 with `urllib.request` (reading the error's body from `HTTPError.read()`), comparing with the text of the
    `ValueError` that `host.send` raises for the same message, caught in the test.
  - Criterion 15's three headers through a raw `socket`, sending headers only and keeping the connection open, with
    `settimeout(2)` on the answer; and `[1`, `\xff\xfe` and a body that is not UTF-8 through `urllib`. Each answer's body
    is `UNDERSTOOD` and holds no "Expecting".
  - Criterion 16: a `turn` message answers 204; `GET /` answers `web_page.PAGE.encode()`. The 403s are left to
    `tests/test_host.py:500`, which is not changed.

**Done when:** these tests pass, and the whole suite passes.

## Step 6. Documentation Sync

Last, as one block. Each entry was checked against what this child changes:

| Entry | Fires? | What |
|---|---|---|
| `README.md` [Public-API] | no | Nothing a player sees changes; the `data_folder` wording is in the release note. |
| `README.md` [Public-CLI-API] | no | No command or option changes. |
| `README.md` [Public-Engine-API] | yes | "Using LeafPeek from Python": one sentence after the example, saying `engine.state.reading` tells how reading goes (`state`, `reason`, `per_second`), with the brief-failure rule in a few words. `ReadingStatus` is not exported from `leafpeek`. |
| `examples/` [Public-Engine-API] | checked | No example reads `state` beyond `snapshot()`; run each once (`.venv/bin/python examples/<name>.py` where it needs no game) or rely on the tests that run them. |
| `examples/web_page.py` [Public-Display-API] | checked | It calls `serve` unchanged; `test_the_example_web_page` runs it. |
| `docs/plugins.md` [Public-Plugin-API] | no | A plugin receives and may draw nothing new. |
| `docs/displays.md` [Public-Display-API] | yes | "The view and the messages": `reading` (three states, seven reasons, `per_second`, and that a brief `timed_out` or `failed` changes nothing until the engine's own notice is due, 3 seconds), `declarations` (the seven keys, `choices` on the core's `font_set` only, `started` and `shown` first, `local` ones only on a local host), a plugin's `settings` and `own_page`. "On a web page": `/send` answers 204, or 400 with the host's reason as plain text, or "Not a message LeafPeek understands.". |
| `docs/design.md` [Design-Decision] | no | No decision in it changes; the view's keys are described in `docs/displays.md`. |
| `CONTRIBUTING.md`, `AGENTS.md` | no | How people and agents work does not change. |
| `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Nothing about recordings, tables or item pictures changes. |
| `docs/compatibility.md` | no | What LeafPeek works with does not change. |
| `docs/release-notes/upcoming/2026-12-16-the-view-s-additions-for-the-web-app-how-reading-goes-the.md` | yes | `## Changed`: the data folder setting's advice for Windows. `## For plugin authors`: the view's four new keys and `/send`'s reason (display authors read this heading too). |

Also in this step:

- The `apps/displays` capability record (`docs/capabilities/apps/displays/description.md`), changed with the
  `capabilities-create` skill, as `capabilities.yaml` declares.

**Done when:** spec criterion 18 holds, and `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and
`tcw validate` pass (criterion 19).

## Acceptance criteria this plan adds or restates

These join the spec's list. Times are on the frame input's clock; no test waits.

**4 (restated).** As the first observation, each of the five reasons that are not brief (`window_gone`, `minimized`,
`off_screen`, `permission_missing`, `stream_lost`) gives `no_picture`, that reason, `None`. After pictures at 4 a second
up to 6.0, each of those five gives the same at 6.1. A picture after it gives `reading` with `per_second` `None` until 5
seconds after that picture.

**20 (new): a brief failure inside a run.** With pictures at 4 a second from 0 to 6.0, then a `timed_out` observation at
6.1: `reading` equals what it was after 6.0 (`reading`, `None`, `4`). A picture at 6.25 then gives `per_second` `4`, not
`None`. Then `failed` observations at 6.5 and at `6.5 + FAILING - 0.25` leave `reading` unchanged. A `failed` at
`6.5 + FAILING` gives `no_picture`, `CaptureReason.FAILED`, `None`, and is the same observation whose events hold the
engine's notice ("No pictures of the game are arriving"). A picture after it starts a new run: `per_second` `None` for 5
seconds. The test reads `FAILING` from `leafpeek.engine.loop`, so it follows the constant.

**21 (new): a brief failure before any picture.** A new engine given `timed_out` at 0 and at `FAILING - 0.25` stays
`waiting`; at `FAILING` it gives `no_picture`, `CaptureReason.TIMED_OUT`, `None`.

## Review slices

About 150 lines each, by concern:

| Slice | Steps | Files | The contract it must honor |
|---|---|---|---|
| A. The engine's `reading` | 3 | `leafpeek/engine/reading_status.py`, `leafpeek/engine/loop.py`, `tests/test_reading_status.py` | "The rule"; the spec's `per_second`; raising leaves it as it was; `_explain` unchanged in behaviour |
| B. The view | 2, 4 | `leafpeek/host/settings.py`, `leafpeek/host/host.py`, `tests/test_settings.py` (the declaration test), `tests/test_host.py`, `tests/test_host_settings.py` (new tests) | criteria 5 to 13; old keys unchanged |
| C. `/send` and `data_folder` | 1, 5 | `leafpeek/host/web_page.py`, `leafpeek/host/settings.yaml`, `tests/test_web_page.py`, the two `data_folder` tests | criteria 14 to 17; Python's own error text never sent; no read that can block |
| D. Documents | 6 | `docs/displays.md`, `README.md`, the release note, the capability record | criterion 18; plain language |

## Verification

What the tests cannot check, and who checks it:

- **`PAGE` is unchanged** (criterion 16's "same bytes as before"): the test compares with `PAGE` itself, which would pass
  even if `PAGE` changed. The reviewer checks that `git diff main -- leafpeek/host/web_page.py` touches only `Handler`
  and adds `UNDERSTOOD`.
- **Every old key keeps its value** (criterion 13): the tests check the key sets and the existing tests pass; the reviewer
  checks in the diff that each old key's expression in `view()` is the same.
- **`per_second` is about 4 on the real game, and no flicker on a real brief failure:** the owner, in QA step 1. A real
  brief failure cannot be caused on purpose; if one is seen in play, `reading` should stay `reading`.
- **Windows:** nothing here differs by system; the Windows session runs the suite as usual.

## For the orchestrator

- **The brief-failure clock.** This plan counts the 3 seconds from the first brief failure, as the engine's notice does,
  so the two agree to the observation. Your comment says "no picture has arrived for" 3 seconds, which counts from the
  last picture: a quarter of a second earlier on the Mac. Say if you want the literal one; it changes one line
  (`_reading_after` would compare with the last picture's time) and criterion 20's numbers.
- **The spec text** still holds the dropped non-goal and risk. This plan says it replaces them; edit the spec too if the
  reviewer should not see both.
- **Before any picture**, a brief failure keeps `waiting` (criterion 21). That is this plan's extension of your rule to
  the start, so the page does not show "no picture" for a slow first capture.
