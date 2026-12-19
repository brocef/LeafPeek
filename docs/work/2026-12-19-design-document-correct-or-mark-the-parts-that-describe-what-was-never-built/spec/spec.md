# Spec: make the design say what exists

## Capability changes

None. Only `docs/design.md` changes; no player, plugin author or program sees anything different.

## Problem

`docs/design.md` describes parts that were never built, or were built differently, as if they existed. An agent that follows it writes code against something that is not there.

The request named seven places. This spec compares sections 1 to 18 with the code at commit `989781db`. Design line numbers below are from that commit.

How it was compared:

- The sections were read beside the code they describe.
- A script listed every name and path in backticks or listings that occurs nowhere in the repository's code. Each one was then looked at.
- Not run: the tests, the game, and anything on Windows. What the design says was *measured* (times, colours, what Windows does) was not measured again.

## Goals

- Each place in the table says what the code does, or says in a few words that it is planned and not built, with the work item or milestone that plans it.
- A reader can tell the two apart without opening the code.

## Non-goals

- Changing code or tests, also where the code does less than the design asks.
- Changing the rules of section 2, any decision or its reason, or the history in section 19.
- Changing the milestones' plans (section 17), except the one list in row 70.
- Deciding whether an unbuilt part is still wanted. Those are under "Questions".
- Rewriting what is correct but long.

## Design

### The three answers

- **Correct:** something else was built. The text then says what exists.
- **Mark:** it is planned and not built. The text stays, shortened where it helps, and begins with the same words everywhere: "**Planned, not built** (the item or milestone)."
- **Remove:** nothing plans it and something else took its place.

When a whole subsection is unbuilt, one mark at its top is enough. A listing that mixes both shows only what exists, and the planned part follows as marked text.

### Short names for the plans

| Short name | Work item |
|---|---|
| M1, M3, M4, M5 | the milestones' items, `2026-12-01-milestone-1-…`, `-3-…`, `-4-…`, `-5-…`, all at request |
| covered bar | `2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting`, in M1 |
| percentage bar | `2026-12-03-record-the-percentage-only-exp-bar-with-a-character-of-level-57-or-more`, in milestone 0 |
| party size | `2026-12-06-read-the-party-size-from-the-party-list` |
| agent on Windows | `2026-12-12-a-capture-agent-on-windows-feeds-an-engine-on-another-computer`, in milestone 6 |
| game's place | `2026-12-15-the-game-s…`, part A of the plugin architecture |
| settings window | `2026-12-15-the-new-settings-window-switches-per-plugin-and-on-off-and-number-settings-changed-in-the-window` |

### The table

Code paths are inside `leafpeek/` unless they begin with `tests/`, `examples/`, `web/` or `pyproject.toml`. "None" means that a search of the repository's code found nothing.

#### Sections 1 to 4: overview and terms

| No. | Place | The design says | The code does | Answer |
|---|---|---|---|---|
| 1 | 1, line 17 | it works out the interface's size and drawing method | only normal or double size (`engine/analysis.py:62`, `:88`) | Correct |
| 2 | 1, lines 27-28; 1.1, line 52; 1.3, lines 76, 82; term "Analyzer", 208; diagram, 235-247 | other ways of reading can be swapped in and compared | none | Mark: M1, M5 |
| 3 | 1, line 29; 1.1, line 56 | programs and plugins are installed while LeafPeek runs | plugins are folders found once, when the host starts (`host/host.py:83`, `host/plugins.py:121`) | Mark: M3 |
| 4 | 1.1, lines 50-51; 1.3, lines 76, 83; terms, 212-215; diagram, 233-238 | a capture agent and a frame stream | none | Mark: M4 |
| 5 | 1.1, lines 58-59 | helpers use only the public extension interface | two import internal modules (`helpers/deaths.py:5-6`, `helpers/exp.py:5`) | Correct, also at 8, lines 1276-1278 |
| 6 | term "Display mode" and "Anchor", 186-189 | a scale and a drawing method, detected from anchors | as row 1 | Mark: M1 |
| 7 | term "Extension", 216-217 | it may add templates, helpers and analyzers | panels, readers, checks and values only (`extend.py:203-208`); helpers are given to `Engine(helpers=…)` (`engine/loop.py:80`) | Correct |
| 8 | diagram, 240 | extensions run in worker processes | they run in the engine's process (`engine/analysis.py:41`) | Mark: M3 |

#### Section 5: platform layer and frames from elsewhere

| No. | Place | The design says | The code does | Answer |
|---|---|---|---|---|
| 9 | 5, lines 274-277; diagram, 236; 15, line 2310 | an interface `Hotkeys` | none in `platform/base.py` | Mark: no item found; 5.3 says "deferred" |
| 10 | 5, lines 261-298 | the interfaces' listing | lacks `WindowFinder.backing_scale` (`platform/base.py:118`) and `Canvas` (`:149`); `handle`'s argument is `handler` (`:294`) | Correct |
| 11 | 5.2, line 374 | without permission, a `problem` event says what to allow | at the start `LocalCapture.open` raises `PermissionError` with the explanation (`engine/inputs.py:90-97`); later only `capture_paused` with the reason (`engine/state.py:186`), since `_explain` covers only `timed_out` and `failed` (`engine/loop.py:36`, `:284`) | Correct, and mark the event while running: own work item, 2026-12-19 |
| 12 | 5.2, line 377 | `stream_lost` means a frame stream's connection dropped | pushed pictures give it after 3 seconds without one (`engine/inputs.py:215`) | Correct |
| 13 | 5.2, lines 380-381 | the doctor warns when a source cannot see through windows | it does not (`tools/doctor.py:21-68`), and both sources can (`platform/mac/capture.py:89`, `platform/win/capture.py:84`) | Remove that half sentence |
| 14 | 5.4, lines 482-489 | the shared tests check closed, minimized and moved windows | the shared file checks size, colour order, closing, and three sources in turn (`tests/platform_contract/test_contract.py:40`, `:53`, `:63`, `:89`); the rest is tested only on Windows (`test_win_own_window.py`) | Correct |
| 15 | 5.5, lines 499-500, 506, 511-519 | a frame stream over a WebSocket, and `leafpeek capture-agent` | none | Mark: M4, agent on Windows |
| 16 | 5.5, line 501; 12.2, lines 1709-1710 | `engine.submit(entry)` with stream entries | `PushInput.submit(picture, again=False)`, a PNG or an array (`engine/inputs.py:183`) | Correct |
| 17 | 5.5, lines 530-533 | a lossy picture gives a `problem` event | `submit` raises `ValueError` for anything but a PNG (`engine/inputs.py:31-32`) | Correct |
| 18 | 5.5, lines 535-546 | only certain areas are sent, on the engine's instructions | none | Mark: M4 |
| 19 | 5.5, lines 548-550 | below 1 picture a second, a `problem` event | no such check (`engine/inputs.py:78`) | Correct; the measuring stays with M4 |
| 20 | 5.5, lines 552-554 | a dropped stream gives `stream_lost` | true of pushed pictures only (row 12) | Correct, with row 12 |
| 21 | 5.5, lines 556-562 | other addresses always need a secret; TLS; a container image in `docker/` | none of the three. `browser-share --network` and `browser-app --network` let in listed addresses with no password (`tools/browser_share.py:338-348`, `host/web_page.py:184`), as section 2, lines 123-128, decided | Mark: M4, and name the exception of section 2 |

#### Section 6: reading the screen

| No. | Place | The design says | The code does | Answer |
|---|---|---|---|---|
| 22 | 6, lines 569-572; 6.7, 878-918 | the analyzer interface: choosing, slow ones, shadow mode, agreement rule, comparing | none | Mark: M1, M5 |
| 23 | 6.1, line 583; 6.3, lines 720-726 | a panel finder remembers each panel and checks it cheaply | every panel's `locate` searches every picture (`engine/analysis.py:20`, `:169-171`) | Correct |
| 24 | 6.2, lines 613-614, 627-656 | a display mode finder with candidates, anchors, 20 and 8 passes, and a `problem` event | it tries normal size, exact double size, then near copies of double size (`engine/analysis.py:62`, `:88`, `:173-183`), afresh for each picture | Mark: M1; say first what exists |
| 25 | 6.2, lines 653-656; 10, 1575-1576 | `unsupported_display_mode` after 20 pictures with an anchor in view; a covered bar leaves the mode unknown | `StatusBar.locate` gives it after one picture whenever it finds no badge or label, also when the bar is covered (`builtin/status_bar.py:78-86`) | Mark: covered bar; say what happens now |
| 26 | 6.2, lines 658-662 | the filter is drawn onto templates | none | Mark: M1 |
| 27 | 6.3, lines 709-718 | the listing: `movable`, `anchors`, `locate(frame, mode, last)`, a default search | `name`, `areas` and `locate(pixels) -> PanelPlace \| Reading`, with no default (`extend.py:127-133`) | Correct |
| 28 | 6.3, line 727 | a closed panel is "absent" | its values are None with the reason `locate` gives, such as `not_open` (`engine/analysis.py:45`) | Correct |
| 29 | 6.3, lines 729-732 | a reader whose area is covered says `covered` | name and job do (`builtin/status_bar.py:213`, `:225`); the numbers say `unreadable` (`:127`) | Correct |
| 30 | 6.4, lines 762-763; 15, 2305, 2365 | Tesseract is allowed, and optional, for free text; an `ocr` extra | nothing uses it; the extras are `mac`, `windows` and `dev` (`pyproject.toml`) | Correct: keep the rule, say that nothing uses it, drop the extra |
| 31 | 6.5, line 834; 6.6, line 876 | the party list's size, and its check | none | Mark: party size |
| 32 | 6.5, line 816 | the inventory gives mesos | mesos are a field of the value `inventory` (`builtin/inventory.py:54`), as the next point says | Remove the line |
| 33 | 6.6, lines 841-853 | the listing: `check(readings) -> readings` | `agrees(values) -> bool`, asked only when every value was read (`extend.py:177`); the engine sets all to None with `disagree` (`engine/analysis.py:194-197`) | Correct |
| 34 | 6.6, lines 862-866 | the level, EXP and percentage must agree with the EXP table | `LevelAndExp.agrees` always answers True, and there is no table (`builtin/status_bar.py:266`, `:275-276`) | Mark: M1 |
| 35 | 6.6, lines 868-874 | with a percentage-only bar, the EXP is worked out and marked estimated | the reader knows only `number_and_percent` (`builtin/status_bar.py:170`) | Mark: M1, percentage bar |

#### Sections 7 and 8: state, events and helpers

| No. | Place | The design says | The code does | Answer |
|---|---|---|---|---|
| 36 | 7.1, lines 930-939 | the listing has `type` and lacks `announced` | no `type`; `announced` exists (`extend.py:157-167`) | Correct |
| 37 | 7.1, lines 951-952 | extension values have a prefix, so they cannot clash | a custom only; nothing checks it | Correct |
| 38 | 7.3, lines 1105-1106 | each gap's start and end are recorded | one flag for each value (`engine/state.py:57`, `:279`) | Mark: no item found; line 923 already says it comes later |
| 39 | 7.5, lines 1201-1202, 1223 | events `display_mode_changed`, `panel_shown`, `panel_hidden` | none | Mark: M1 for the first; no item found for the other two |
| 40 | 7.5, lines 1205-1206 | events `value_added`, `value_removed`, `helper_restarted` | none | Mark: M3 |
| 41 | 7.5, line 1198 | `game_window_lost` carries the window's size | it carries nothing (`engine/state.py:212`) | Correct |
| 42 | 7.5, line 1204 | `problem` covers permission, lossy pictures, and plugins turned off | it covers pictures not arriving, an engine error, a failed helper, and a name not read in an identity check (`engine/loop.py:293`, `:310`, `engine/helping.py:38`, `engine/state.py:251`) | Correct |
| 43 | 7.5, line 1213 | `value_changed` carries the value's name and `estimated` | `old`, `new`, `first`, `across_gap`; `old` and `new` are by name (`engine/state.py:329-330`) | Correct; `estimated` goes with row 35 |
| 44 | 7.5, line 1218 | extensions may make their own events | only helpers can (`extend.py:203-208`, `helpers/__init__.py`) | Correct |
| 45 | 7.5, lines 1226-1228 | independent helpers are ordered by name | built-in ones in a fixed order, then the program's in the order asked, each after those it needs (`engine/helping.py:43-60`) | Correct |
| 46 | 7.6, lines 1234-1237 | the plugin kit has `subscribe()` | the host makes one subscription for each plugin, from `events` in its `plugin.yaml` (`host/host.py:106`, `host/plugins.py:76`) | Correct |
| 47 | 7.6, lines 1266-1272 | reconnecting, a run identifier, recent events kept | none | Mark: M3 |
| 48 | 8, lines 1298-1299 | helpers have the readers' time limit | neither has one, as line 1281 says | Mark: M3 |
| 49 | 8.2, lines 1317-1323 | EXP across level-ups comes from the table | one level-up is always an estimate; more than one gives None with `table_missing` (`helpers/exp.py:68-82`) | Mark: M1; say what happens now |

#### Sections 9 to 11: templates and game data

| No. | Place | The design says | The code does | Answer |
|---|---|---|---|---|
| 50 | 9, lines 1444-1445; 10, 1571-1576 | templates are drawn at the display mode and cached; the doctor reports the mode | the picture is brought to normal size and compared with normal-size templates (`engine/analysis.py:173-184`); the doctor runs no reader | Correct |
| 51 | 10, lines 1580-1581 | extensions refer to built-in templates by name | no interface for it in `extend.py` | Mark: M1 ("template tools", 12.6, line 1990) |
| 52 | 11, lines 1596, 1640-1650 | an EXP table, and `leafpeek build-tables` | neither | Mark: M1, and open question 8 |

#### Section 12: programs, plugins and extensions

| No. | Place | The design says | The code does | Answer |
|---|---|---|---|---|
| 53 | 12.1, lines 1668-1670 | plugins and extensions can be added while running; extensions have their own processes | plugins can be turned on and off, not added; extensions are given when the engine is made (`engine/loop.py:79`) | Mark: M3 |
| 54 | 12.2, lines 1681-1711 | the example: `StreamInput`, `serve_plugins`, `event.new`, `panel_hidden`; engine names; `leafpeek.start()` | none exist; the values are in `event.data["new"]` (`examples/changes.py:14`); the public names are at `__init__.py:12-13` | Correct the example; mark streams and engine names: M4; remove `start()`, which nothing plans |
| 55 | 12.3, lines 1715-1741 | `connect()`, `run_forever()`, `resume`, `snapshot`, `frames`, over a WebSocket | `Plugin()` with `on`, `draw`, `data`, `run` and others (`plugin.py:180-231`), over lines of JSON on standard input and output (`host/plugins.py:235`, `:499`, `:651-662`, `:720`, `:782`) | Correct; mark the WebSocket: M3 |
| 56 | 12.3, lines 1745-1747 | plugins with windows run where the window should be | question 10's answer (line 2565): plugins draw no windows; the host's overlay draws for all | Remove |
| 57 | 12.4, lines 1751-1766 | a plugin asks for helpers when it connects | the host turns on every built-in helper (`host/host.py:99`) | Correct |
| 58 | 12.5, line 1913 | `leafpeek run` can receive a frame stream | local capture only (`tools/run.py:116`) | Mark: M4 |
| 59 | 12.5, lines 1915-1916, 1927 | it installs, removes and lists plugins and extensions, each in its own Python environment | none | Mark: M3 |
| 60 | 12.5, line 1919 | a plugin that keeps crashing gives a `problem` event | it is shown as that plugin's problem in the view (`host/plugins.py:756-759`) | Correct |
| 61 | 12.5, lines 1925-1926 | the window that shows each plugin's settings is planned | the web page shows them (`web/library/src/pages/Settings.tsx`); the overlay's window opens the file (`host/settings_window.py:164`) | Correct; mark the overlay's: settings window |
| 62 | 12.5, lines 1939-1941 | the manifest has a name, version, helpers and frames; an address and a token are passed | `title`, `command`, `events`, `on`, `settings`, `short_title`; the name is the folder's (`host/plugins.py:71-108`); nothing is passed | Correct |
| 63 | 12.6, lines 1981-1984, 2054-2060 | `engine.add_extension(…)`, and adding and removing while running | extensions are given when the engine is made; the host passes none (`host/host.py:99`) | Mark: M3. The two points at 2054-2060 read as fact although the part above them is marked |
| 64 | 12.7, lines 2077-2081; 12.3, line 1737 | plugins and programs can ask for whole frames | none | Mark: no item found; see question 2 |
| 65 | 12.8, lines 2103-2112 | the view's `share`, and `GameWindow.frame` | neither (`host/host.py:218-235`, `platform/base.py:37-48`) | Mark: game's place |
| 66 | 12.8, lines 2115-2116 | the overlay will read the shared look | it does (`overlay.py:15`, `host/overlay_layout.py:19`) | Correct |

#### Sections 13 to 18: tools, tests, files and plans

| No. | Place | The design says | The code does | Answer |
|---|---|---|---|---|
| 67 | 13, lines 2134-2138, 2158, 2163, 2165-2168 | `run`'s `plugins` and `extensions`, `engine`, `capture-agent`, `compare`, `build-tables`, `leafpeek.testing` | none (`cli.py:27-28`); the section leaves out eleven commands that exist, such as `overlay`, `items` and `browser-app` | Mark the first group: M3, M4, M1; add the missing commands, one line each |
| 68 | 13, lines 2139-2142, 2146-2147, 2169-2170 | the doctor prints the display mode and runs every reader; `record` takes a stream; every reader's results and every pass's time are counted | the doctor prints permission, window, sizes, font set and 20 capture times (`tools/doctor.py:28-65`); `record` uses local capture; nothing counts results or times passes | Correct; the counting is marked M1 ("full-pass timing") |
| 69 | 14.1 to 14.4: 2177-2197, 2206-2207, 2242-2253, 2273-2285 | tests in six display modes; recordings written as crops; labelled sequences; extension tests in a worker; protocol and remote tests | sizes 1× and 2× (`tests/test_sizes_recording.py:22`, `tests/test_status_bar_recordings.py:50`); whole PNGs are written (`frames/recording.py:101-110`), crops only read (`frames/replay.py:30-45`); extension tests in the process (`tests/test_extension.py`) | Mark: M1 (modes), M3 (worker, protocol), M4 (remote); correct the rest |
| 70 | 17, lines 2535-2537 | shops, inventory, item details and gain messages are wanted later | all are read (`engine/loop.py:31`) | Correct: leave only what is missing, such as the player's place on the minimap |
| 71 | 15, lines 2303-2360 | the file tree | `frames/stream.py`, `frames/agent.py`, `engine/display.py`, `panels.py`, `analyzers.py`, `observation.py`, `workers.py`, `state/`, `serve/`, `testing/`, `builtin/tables/`, `docker/` and two examples do not exist; about 30 files and folders, `web/`, `look/` and `overlay.py` among them, are not listed | Correct: the tree shows what exists, folder by folder; planned files are left to their milestones |
| 72 | 15, lines 2362-2367 | it depends on a WebSocket library | none; PyWinRT, which Windows needs, is missing (`pyproject.toml`) | Correct; the WebSocket library goes with row 55 |
| 73 | 16, lines 2377-2378, 2398-2399; 16.2, 2430-2431 | templates are drawn as the game draws; each third-party extension has its own process | rows 8 and 50 | Mark, in a few words: M1, M3 |

### What stays as it is

- **Section 2.** It names the capture agent and the overlay on a server, which are not built. The text states rules for them, so it stays.
- **Places already marked:** 7, lines 922-924; 12.2, 1677-1679; 12.5, 1770-1772; 12.6, 1986-1992 and 2024. They stay, in the same words as the new marks where that is easy.
- **Section 19** and the milestones' own text.

### Where the code does less than the design asks

No safety rule of section 2 was found broken. Three demands are not met, and the text alone cannot settle them:

1. **The EXP check does nothing** (row 34). The design asks that a misread level or EXP be refused by the table. Without the table, only the rules on changes protect these values (`builtin/status_bar.py:278-285`).
2. **A permission lost while running gives no `problem` event** (row 11). A program sees only `capture_paused`.
3. **5.5 and section 2 disagree** about other computers without a password (row 21). The code follows section 2, the later decision.

### Questions

1. **Extensions from outside.** The plugin architecture's spec, goal 6, says that readers are part of LeafPeek and "not added from outside (the owner, 2026-12-08)". M3 and M5 still plan worker processes and an extension in its own package. Rows 8, 53, 59, 63 and 73 mark them as planned until this is decided.
2. **Whole frames for plugins** (row 64). The same goal says that plugins get "never pictures". 12.7 offers them.
3. **No plan found** for hotkeys (row 9), a record of each gap (row 38), and the events for panels shown and hidden (row 39). They are marked without an item.

## Decisions

The orchestrator approved the 73 rows on 2026-12-19, with these additions:

1. **A permission lost while running** (row 11). The design keeps its demand for a `problem` event. The text says that today only
   `capture_paused` comes, and that a work item covers it. The orchestrator files that item.
2. **Extensions from outside and whole frames for plugins** (questions 1 and 2; rows 8, 53, 59, 63, 64 and 73). They are marked as
   planned. 12.6 and 12.7 each say once that goal 6 of the plugin architecture says otherwise and that this is open. The owner
   decides.
3. **The EXP check** (row 34). The text says that `agrees` always answers True today, and that the rules on changes and the ranges
   of needs (7.2) protect these values.
4. **Two unmerged branches**, `covered-bar-mac` and `test-speed-mac`, also edit the design. The lines they change stay as they are
   where that is possible.
5. **No plan found** (question 3). These marks say "no work item yet".

## Acceptance criteria

1. Each of the 73 rows is carried out as its answer says, or the implement round says why not.
2. Every marked place holds the words "Planned, not built" and names a work item, a milestone or an open question, or says that no item plans it.
3. These names stay in sections 1 to 18 only in text marked as planned: `add_extension`, `AnalysisContext`, `display_mode_changed`, `panel_shown`, `panel_hidden`, `value_added`, `value_removed`, `helper_restarted`, `engine_restarted`, `serve_plugins`, `StreamInput`, `Hotkeys`, `capture-agent`, `build-tables`, `leafpeek.testing`.
4. These are gone from sections 1 to 18: `TemplateRef`, `movable:`, `run_forever`, `leafpeek.start()`.
5. Every file and folder in section 15's tree exists (`git ls-files`).
6. The listings of `PanelDefinition`, `GroupCheck` and `ValueDefinition` have the names and arguments of `extend.py`.
7. The diff of `docs/design.md` has no changed line in section 2 or section 19.
8. Only `docs/design.md` and this item's own files change. `tcw validate` passes.

## Risks

- **A mark grows old.** When a planned part is built, its mark must go. The words are the same everywhere, so a search finds them.
- **A wrong row.** A place may be built under a name the search did not find. Each row cites the code, so the review can check it.
- **Other work changes the same file.** Branches that edit the design at the same time may conflict. The change is made in one round, on a fresh copy of main.
