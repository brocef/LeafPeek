# Plan: the web pages show the status bar's values

The spec's criteria are written as C1 to C16. Work in a worktree with Node 24 (`.nvmrc`); run `npm ci` at its root once.

## Steps

### 1. The engine's state says when the newest picture was taken (part of C16)

Files: `tests/test_reading_status.py`, `leafpeek/engine/loop.py`.

1. In `tests/test_reading_status.py`, write the tests first, with the file's own `picture` and `none` helpers:
   - `state.picture_time` is `None` for a new engine, and the picture's time after each picture;
   - it stays as it was after one `TIMED_OUT` and one `FAILED`, and is `None` on the observation where `reading` first says
     `no_picture`, `FAILING` seconds after the first failure;
   - it is `None` at once for each reason in `NOT_BRIEF`, and a time again after the next picture.
2. In `StateView`, add `picture_time: float | None = None`, with a comment that says it is the time of the newest picture, on the
   clock of the values' `read_at`, and `None` when no picture arrives.
3. In `Engine.process`, after `_values` and `reading` are set: for an observation with a picture, set it to `seen.time`; for one
   without, set it to `None` when the new `reading.state` is `no_picture`, and otherwise leave it.

`tests/test_engine.py` lists the state's public names, so `picture_time` is added there (found at implement).

Do not use the engine's own `_picture_time`: it is kept only in development mode, for reports, and is cleared by other rules.

Done when: `.venv/bin/pytest tests/test_reading_status.py tests/test_engine.py` passes.

### 2. The host puts the values in the view (C1, C2, C3, C12 to C16)

Files: `tests/test_host.py`, `leafpeek/host/host.py`.

1. In `tests/test_host.py`, write the tests first:
   - the engine processes one observation of `frame_with("level-41")` and the view's `values` are C1's;
   - with the file's stand-in `_State`, which gains `picture_time` (an argument, `None` by default), and `Accepted` values: C2's
     cases, each with `visible` true and false, and `inventory` and `exp_format` left out;
   - before any picture, `values` is `{}`;
   - C12 to C16, one test each. A helper replaces `analyse` in `leafpeek.engine.loop` with a function that answers the readings
     the test gives, and calls `host.engine.process` with an `Observation` at a fixed time.
   For the ages, replace `time.monotonic` as the host module sees it with a number the test sets, so that nothing waits. For C12
   to C15 it is 1.09 seconds after the last observation, when an age is greatest. For C16's timed-out capture it is 1.25 seconds
   after the last picture: the next capture starts 0.25 seconds after it and takes 1 second.
2. In `test_the_view_says_how_reading_goes`, add `"values"` to the expected keys.
3. In `leafpeek/host/host.py`, add the tuple `STATUS_BAR_VALUES` with the spec's ten names, and a method
   `_status_bar_values(now)` that answers the object of Decision 2. It reads `state.picture_time` first and then takes one
   `snapshot()`, with a comment that says why in that order. It does not look at `visible`. `view()` adds it as `values`, with the
   `now` it already has.
4. Add a test for that order: a stand-in state whose `snapshot()` also moves its `picture_time` on, as a picture handled in
   between would, and answers values read at the new time. Their age is `None`. Then one whose values were read at the time
   before: their age is `None` too, for that one view.

Done when: `.venv/bin/pytest tests/test_host.py tests/test_host_process.py tests/test_host_settings.py` passes.

### 3. The library reads the key (C8)

Files: `web/library/test/view.test.ts`, `web/library/src/read/view.ts`, `web/library/src/index.ts`.

1. In the test, add `values: null` to `EMPTY`. Add cases for a well-formed object, a key that is not an object, and entries with
   a missing `value`, a `value` that is a list, `true` or not a finite number, and an `age` that is missing, negative, 1.5 or
   a text.
2. In `view.ts`, add `ViewValue` (`value: number | string`, `age: number | null`) and `values: Record<string, ViewValue> | null`
   to `ReadView`, and read it with the helpers in `basics.ts`.
3. Export the type `ViewValue` from `index.ts`.

Done when: `npm test` passes.

### 4. The card on Overview (C4, C5, C6, C7, C8)

Files: `web/library/test/pages/overview.test.tsx`, `web/library/src/pages/StatusBar.tsx` (new),
`web/library/src/pages/Overview.tsx`, `web/library/src/pages/App.tsx`.

1. Write the tests for C4 to C8 in `overview.test.tsx`, giving `values` through the existing `view({...})` helper. Also check
   that there is no card when the view has no `values`.
2. `StatusBar.tsx` takes the values and draws a card (`lp-card lp-w6`, labelled "Status bar") holding one `Pairs` part with the
   six lines. Each line's value is made with `readValue`: its text, its `tone` (`remembered` or `unknown`, else none) and its
   `note`. Numbers go through `numberText` and ages through `ageText`. When a line has two notes (an older folded name), they
   are joined with "; ". The Name line takes the newer of the two names, and `character_name` when they are equally new; a `null`
   age is newer than 0.
   `web/library/src/styles.css` gains one line, which puts the value of a pair at the right edge above its note (found at implement).
3. `Overview` takes `values` and draws the card first when it is not `null`. `App` passes `view.values`.

Done when: `npm test` passes, and `npm run check:next` passes (the library's exports changed in step 3).

### 5. The built app (C10)

Files: everything `npm run build:app` writes under `leafpeek/host/web/app/`; none is edited by hand.

Git must already track the new `StatusBar.tsx` (`git add` it first), since the build's list holds the files Git tracks.

Done when: `.venv/bin/pytest tests/test_built_app.py tests/test_web_library.py` passes.

### 6. Documentation Sync and records (C11)

| Entry | Change |
|---|---|
| `docs/displays.md` [Public-Display-API] | "The view and the messages": `values`, its ten names, `value` and `age`; that a `null` age means accepted from the newest picture, and that values stay so for up to 3 seconds after pictures stop arriving from a browser, and about 4 when local capture fails; and that a value not read is left out. "From another computer on the home network", "What they can do": the named computers also see the character's name, level, job, EXP, HP and MP |
| `docs/design.md` [Design-Decision] | section 12.5: the status bar's values are the core's, in the view and on Overview, not in the Debugger's panel, and why, in one short paragraph dated with the day it is done. Section 7.3: a value is current when its `read_at` is at or after `state.picture_time`, and why `visible` does not say that |
| `README.md` [Public-API] | the sentence on what `leafpeek run`'s page has: the Overview also shows the character's level, EXP, HP, MP, name and job |
| `README.md` [Public-Engine-API] | "Using LeafPeek from Python", where `engine.state.snapshot()` is described: one sentence on `engine.state.picture_time` and how to tell with it that a value is current |
| `docs/release-notes/upcoming/<this item's folder name>.md` [User-Visible] | under "New": Overview shows these values, and how an older one looks. Under "For plugin authors": the view's `values`, for displays of your own, and the engine's `state.picture_time` |
| `docs/capabilities/tools/plugins-web-page`, `docs/capabilities/apps/displays` | one sentence each, through the `capabilities-create` skill |

Entries looked at that need no change: `examples/web_page.py` (it serves the same page and reads none of the view),
`docs/plugins.md` (plugins receive and draw the same), `docs/compatibility.md` (no reader's limit changes), `examples/` (none needs the
new attribute), and README's commands.

Done when: `tcw validate` passes.

### 7. The whole check (C9)

Run `.venv/bin/pytest`, `npm test`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate`; all pass. For C9, the
difference from main names no file that the criterion lists.

## Verification

What the tests cannot check is in the QA plan (the item's comment): the real page while the game is played and shared from a
browser, how the violet older values look beside the current ones, a real change of character, and the page opened from the
second computer.

Before qa, the implementer opens the page from a development run in the Claude Chrome profile, and looks at the card with
current values, older values and "Not read".
