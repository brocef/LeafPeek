# Plan, part 2: read only what is needed

Three steps, each merged alone, in this order. After step 1 and after step 2 a player notices nothing. Step 3 turns it on, with its documents.

**Size:** about 110 lines of Python, 25 of TypeScript, 300 of tests and 80 of documents, in about 35 files. No change under `leafpeek/platform/`, no new dependency.

## Step 1: the engine can leave a panel unread

Nobody asks for it yet, so everything is read as before.

| File | Change |
| --- | --- |
| `leafpeek/engine/analysis.py` | `analyse(..., needed: frozenset[str] \| None = None)`; None means all. A reader of a found panel that is not in it is not run: its values are `Reading.none("not_needed")`, and its area has that reason. What the search for such a panel says of unread parts is left out. |
| `leafpeek/engine/state.py` | `observe(..., unneeded: frozenset[str] = frozenset())`: units with one of these names are forgotten and not judged, and the names are taken out of the visible ones, also where `unseen` has them. |
| `leafpeek/engine/loop.py` | `Engine._needed`, None at first, and `Engine._need(panels)`, which replaces it whole. `process` reads it once, at its start, and passes it to both. |
| `leafpeek/helpers/gains.py` | No `gain_lines` in the state: `_start()`, then return. |
| `leafpeek/host/diagnostics.py` | `Failures.of` passes over `not_needed`, as it does `ambiguous`. |
| `leafpeek/plugins/debugger/main.py` | `boxes` leaves out an area with that reason, which it can see in the one drawing before the next picture. |

**Tests,** each seen failing without its change:

- `tests/test_needed.py`, new: criteria 2, 5, 8 and 9, and that an `Engine` reads everything (12), on generated pictures.
- `tests/test_gains.py`: criterion 6.
- `tests/test_parts_engine.py`: criterion 2 for parts, with a panel that becomes needed between two parts.

**Documents:** `docs/design.md` 6.3 (looked for and not read) and 7.3 (the values are forgotten).

**Done when** these pass, and the near tests: `test_state.py`, `test_parts_*.py`, `test_gains*.py`, `test_debugger.py`, `test_now.py`.

## Step 2: the page can say it

The host does not send the two fields yet, so the page looks as before.

| File | Change |
| --- | --- |
| `web/library/src/read/view.ts` | `not_needed: string[]` and `silent: string[]`, both empty where the view has none. |
| `web/library/src/pages/Now.tsx` | The two sentences of the spec, section 5. `not_needed` goes before "in the picture" and "not in the picture". The title of a silent plugin comes from the view's plugins. |
| `web/library/src/pages/Overview.tsx`, `App.tsx` | Pass them on. They are kept with `areas` and `now` while a picture is missing. |
| `leafpeek/host/web/app/` | By `npm run build:app`, never by hand. |

**Tests:** `web/library/test/view.test.ts` and `web/library/test/pages/now.test.tsx` (criterion 10); `tests/test_built_app.py`.

**Done when** `npm test` and `npm run check:next` pass at the root, and in `official-web-app/` `npm run library`, `npm test` and `npm run test:full`.

## Step 3: the plugins say what they need, and the host goes by it

| File | Change |
| --- | --- |
| `leafpeek/host/plugins.py` | `Manifest.reads: frozenset[str] \| None`. `read` takes a list of known panel names, or `all`; anything else gives None and a line in the log. Known names come from `BUILT_IN_EXTENSIONS`. An event in `Gains.produces` adds `gain_messages`. `Plugins.needed()` gives the union for the plugins that are on, or None when one is silent; `Plugins.silent()` their names. |
| `leafpeek/host/host.py` | The argument `reads: Iterable[str] \| None = None`: what the program itself needs, None for everything. `_need()` puts together the status bar, the minimap, that and the plugins', gives it to the engine and logs a change. Called in `__init__` before the engine starts, and in `_step` after messages and settings and before the state is taken. `view()` gives `not_needed` and `silent`. |
| `leafpeek/tools/run.py`, `leafpeek/tools/browser_app.py`, `leafpeek/host/process.py`, `leafpeek/host/in_browser.py` | `reads=()`. |
| `plugin.yaml` of `progression_tracker`, `market_analyzer`, `debugger` and `devtools/development` | The lines of the spec, section 2. |

**Tests,** each seen failing without its change:

- `tests/test_needed.py`: criteria 1, 3, 4 and 12, and that a plugin that crashed and waits to start again keeps its panels.
- `tests/test_progression_tracker.py`: criterion 7.
- `tests/test_in_browser.py` and `tests/test_reader_in_browser.py`: criterion 11. See with `-rs` that the second ran.
- `tests/test_host.py`: the view's two new names in the list of its names (line 848).
- Criterion 13 in `tests/test_in_browser.py`, if `report-pictures` is in main by then; else that branch adds it.

**Records:** the capabilities and the taxonomy term in `capabilities.yaml`, with the skills `capabilities-create` and `taxonomy-create`.

### Documentation Sync

| Document | What |
| --- | --- |
| `docs/plugins.md` | `reads` in the example and a section of its own: the names with their values and events, `all`, no line, events that bring their panel, and to try the plugin alone. The reason `not_needed` of an area. "The first `state` holds all the values" becomes: all that were read so far; those of a panel that nobody needed before come with the next picture. |
| `docs/displays.md` | `not_needed` and `silent` in the view; `Host(reads=...)`; the values of `host.engine`. |
| `docs/privacy.md` | The words of the spec, section 8. |
| `docs/design.md` | 6.5 and 12.3 to 12.5: the decision, why panels are still looked for, and why a silent plugin or program gets everything. |
| `docs/bundled-plugins.md` | What each plugin reads. |
| `docs/items.md` | Learned only while the panel is read. |
| `docs/recordings.md` | A development report can say `not_needed`. |
| `docs/for-developers.md` | `reads=()` in the example that makes a `Host`. |
| `README.md` | One sentence at "Read on your own computer". |
| `docs/release-notes/upcoming/<this item>.md` | For players; and under the plugin interface, `reads`. |

**No change needed:** `docs/compatibility.md` (what can be read stays the same), `docs/screenshots/` (both plugins are on there), the site's notice (it makes no claim about what is read), `examples/` (none makes a `Host`).

**Done when** the tests above pass, `check-rules` finds nothing, `tcw validate` gives no error, and `tools/build_reader.py` still packs the four `plugin.yaml` files.

## Before the merge of step 3

- The full suite once on the Mac and once on Windows, by whoever merges.
- A review of the code by two readers, with these questions: can a value from before be compared with a new one; can a plugin lose something without a line in the log; does any sentence of the privacy page say too much.

## Verification

What tests cannot show is in the spec's QA plan: that the sentences are understood, and that turning a plugin on in real play feels immediate.
