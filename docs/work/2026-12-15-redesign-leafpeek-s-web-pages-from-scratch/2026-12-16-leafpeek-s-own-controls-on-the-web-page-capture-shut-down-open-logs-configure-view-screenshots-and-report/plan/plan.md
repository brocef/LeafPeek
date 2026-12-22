# Plan: LeafPeek's own controls on the web page

For the spec beside it (`../spec/spec.md`), whose criteria are named C1 to C23. Both were corrected by their review (comment
20261222T043008Z). Python first, then the page, then the documents.

## Rules for every step

- Write the step's test first and see it fail for the reason the step gives. Then write the code.
- The tests pass after each step, and each step is one commit.
- Python steps: run the named test files with the main tree's `.venv/bin/pytest`.
- Web steps: run `npm test`, then `npm run build:app`, and commit what it writes. `tests/test_built_app.py` fails until then.
- No fixed sleep. `OwnControls` takes its clock and is stepped by the test; waiting on a real thread goes through `tests/waiting.py`.
- No test opens a real place: the opener is always given.
- Nothing under `leafpeek/platform/` and no dependency changes. If a step seems to need one, stop and say so.

## Names used in every step

```python
# leafpeek/host/own_controls.py
class OwnControls:
    def __init__(self, started_with: str, clock: Callable[[], float] = time.monotonic) -> None: ...
    def attach(self, host: Host, targets: Targets, clips: Clips | None = None, opener: Opener | None = None) -> None: ...
    def ask(self, message: Mapping[str, Any], here: bool) -> None: ...   # ValueError with the sentence to answer
    def step(self) -> None: ...                                         # by the program's loop only
    def pass_on(self, send: Callable[[Any], object], message: Any) -> None: ...  # any other message; ValueError once stopping
    def stop(self) -> None: ...                                         # sets `stopping`; the program calls it before host.stop()
    def view(self, here: bool) -> dict[str, Any]: ...
    stopping: bool
```

- `opener` defaults to `desktop.open`, looked up when called, as `Screen` takes it.
- Without `clips`, `capture`, `cancel_capture` and `screenshots` are not offered.
- `pass_on` checks `stopping` and calls `send` under that lock, so no message is answered 204 and then lost.
- `ask` and `view` run on the server's threads and `step` on the loop's, so what they share is under one lock. `step` opens and captures
  outside the lock. An error in either is logged and never ends the program.
- The sentences are constants of the module, word for word as in the spec's table of refusals.

## Steps

### 1. `OwnControls`: checking, opening, stopping

- **Files:** new `leafpeek/host/own_controls.py`; new `tests/test_own_controls.py`; `leafpeek/host/logs.py` and `tests/test_logs.py`.
- **Tests first:** `logs.where` refuses a name that is not plain (C3); an owner the host does not have, `"x"` and `"../../../other"` with that
  file there, is refused for `logs` and `configure` before any lookup (C3); every wrong shape is refused and nothing is noted (C3); `here=False` is refused for each message, before its shape is
  looked at (C2, its own half); `open` gives the opener the `Target` that `LocalTargets` gives, at `step` and not before, once for two
  equal requests (C6); a failure told by the opener, from another thread too, shows for 10 seconds (C7); `shut_down` sets `stopping`, and
  everything after it is refused, `pass_on` included (C11); one log line for each request taken (C12); `view(False)` holds no path (C5, its own half).
- **Code:** the class without Capture. The owner is looked up with `Host.settings_file`, whose keys are exactly `core` and the plugins' names. The keys of each message are compared as whole sets, so an extra key is refused. `True` is not a
  number.
- **Done when:** `tests/test_own_controls.py` passes.

### 2. Capture in `OwnControls`

- **Files:** `leafpeek/host/own_controls.py`, `leafpeek/frames/clips.py`, `leafpeek/frames/keeping.py`, `leafpeek/host/diagnostics.py`,
  `tests/test_own_controls.py`, `tests/test_clips.py`, `tests/test_keeping.py`.
- **Tests first:** a capture from the page has its own note, and the limit counts captures with either note, oldest first; the countdown on a clock the test moves, the refusal of a second capture, and the cancel (C8); a real `Clips` over
  `PushInput` in `tmp_path`, from `saving` to `saved`, and with no picture `failed` (C9).
- **Code:** `Clips.capture` takes the note (by default the overlay's), and `keeping` counts every note in `CAPTURE_NOTES`. `delay` is checked against the `capture_delay` setting's own limits (`settings.core_setting`). The state after a capture comes
  from `Clips.captured`, by the rule `Watcher.notice` uses ("saved " and "saving " are good). Move that rule into one function in
  `leafpeek/frames/clips.py` and use it in both, in `leafpeek/host/diagnostics.py` too.
- **Done when:** those tests and `tests/test_clips.py` pass, and the overlay's notices are unchanged (`tests/test_run.py`).

### 3. The page's server passes them on

- **Files:** `leafpeek/host/web_page.py` (`start` and `serve` take `controls=None`; `/view`; `do_POST`), `tests/test_web_page.py`,
  `tests/test_host.py`, `tests/test_host_process.py`.
- **Tests first:** the 403 cases for each control message (C1); from the listed computer, 400 with the sentence, and a `turn` still 204
  (C2); `/view` here and from the listed computer (C5); every type of message is refused once `stopping`, and never reaches the host
  (C11); a `control` message with no `OwnControls` is answered by the host's refusal; a
  view without `OwnControls` is `Host.view()` exactly. Pins that pass at once, and are said to in the commit: `Host.send` and
  `leafpeek host-process` refuse them (C4).
- **Code:** whether a connection is from here is the first value of `QuietServer.names`, which `_allowed` now drops. Only a message that
  is an object with `type` `control` goes to `OwnControls`.
- **Done when:** the three test files, `tests/test_web_answers.py` and `tests/test_quiet_server.py` pass.

### 4. `leafpeek run` uses them

This is the riskiest step, as it changes how the program ends. It comes alone.

- **Files:** `leafpeek/tools/run.py`, `tests/test_run.py`.
- **Tests first:** with `without_overlay`, a `shut_down` asked in the second step ends `play` with 0, and `Host.stop` is called once; the
  same with the fake `Overlay` (C10); `stopping` is already true when `Host.stop` is called, after a stop request and after the overlay's
  Shut down (C11); a capture asked is taken by the loop.
- **Code:** `play(..., controls=None)` attaches them after `build` (which keeps its three results) and before the host starts. Both loops
  step them after the watcher and end on `stopping`. The `finally` sets `stopping` before `host.stop()`. `_run` makes
  `OwnControls("leafpeek run")` and gives it to `play` and `web_page.start`. The line printed without the overlay becomes "Ctrl+C, or Shut
  down on the page's Controls, stops it."; a new test checks it. With no
  `controls` given, the old line stays, and so does its test; the test of the whole command expects the new one.
- **Done when:** `tests/test_run.py`, `tests/test_settings_window_tools.py` and `tests/test_port_in_use.py` pass.

### 5. `leafpeek browser-app` uses them

- **Files:** `leafpeek/tools/browser_app.py`, `tests/test_browser_share.py`.
- **Tests first:** a `shut_down` ends `_run` with 0 and stops the host once, and while the host stops, `stopping` is true and `/view` is
  still answered (C10); `can` is `configure`, `logs`, `shut_down`; Open log gives
  a path inside `<data folder>/browser-app`.
- **Code:** `OwnControls("leafpeek browser-app")` attached without clips; the loop steps them. The ending is put in the order of `leafpeek run`:
  `stopping`, the host, then the server, which is closed even when the host's stop fails.
- **Done when:** `tests/test_browser_share.py` passes.

### 6. The page: reading `controls`, the route, files, report and Shut down

- **Files:** `web/library/src/read/view.ts`, `src/index.ts`, `src/pages/routes.ts`, `App.tsx`, `Sidebar.tsx`, `Settings.tsx`, `sentence.ts`;
  new `src/pages/Controls.tsx` and `src/pages/useStopping.ts`; `src/styles.css`; tests `view.test.ts`, `routes.test.ts`, `app.test.tsx`,
  `settings.test.tsx`, `sentence.test.tsx`, `keyboard.test.tsx`, and new `controls.test.tsx` in `web/library/test/pages/`; `views.ts` gains a
  `controls()` builder; the built app.
- **Tests first**, in this order, one commit each:
  1. the lenient reader (C22) and the route and sidebar entry, with and without `controls` (C13);
  2. the file buttons on each owner's form (C19), and `told` as banners;
  3. the report card (C20), and the page and foot from another computer (C18);
  4. the confirmation: focus, Escape, what is sent, the command it names, and the settings that could not be saved (C16);
  5. the shutdown's sentences, for the three pages of C17: "was shut down" only at `lost`, and a later view without `stopping` ends it.
- **Code:** a route the view does not offer draws the Overview. `useStopping` holds what the spec's "What the page shows after each" says:
  the last view's `stopping`, or this page's own Shut down once taken. No new sender: buttons use the shell's `send`.
- **Done when:** `npm test`, `npm run check:next` and `tests/test_built_app.py` pass.

**A possible stopping point.** Everything but Capture and View screenshots works here. If the item must land early, leave `clips` out of
`attach` in step 4: `can` then offers neither, since View screenshots stands on Capture's card and needs `clips` too. Do step 8 for what is there.

### 7. The page: Capture

- **Files:** `web/library/src/pages/Controls.tsx`, `src/styles.css`, `test/pages/controls.test.tsx`, `keyboard.test.tsx`;
  `leafpeek/host/settings.yaml` (`capture_delay`: "Seconds Capture waits, so that the mouse can be put on something first.");
  `web/library/test/pages/core-declarations.json` (its copy); the built app.
- **Tests first:** a delay typed just before the click is in the message; 31 sends nothing (C14); counting, cancel, saved, failed and
  refused (C14, C15); Tab order with the card and the confirmation open (C21).
- **Code:** the field checks with `check` from `allowed.ts` and the setting's declaration, and saves the setting when left, as Settings
  does. The countdown's number is outside the `role="status"` line.
- **Done when:** `npm test`, `tests/test_web_page.py` (the copy of the declarations) and `tests/test_built_app.py` pass.

### 8. Documentation Sync, and the records

| File | Entry | Change |
|---|---|---|
| `docs/displays.md` | Public-Display-API | a section "LeafPeek's own controls": the message, the refusals, the view's `controls`, that only LeafPeek's own page server has them, and how a program gives them to `web_page.start`; under the home network, what another computer cannot do |
| `docs/design.md` 12.5 | Design-Decision | a dated decision: the controls belong to the program and not the host; only a connection from this computer may use them; no secret in the address, and why; nothing may forward the page's connections on this computer (a proxy for an HTTPS home page, say). The line on stopping gracefully names the page |
| `README.md` | Public-API, Public-CLI-API | the page's Controls; two ways to stop `leafpeek run` |
| `docs/plugins.md` | Public-Plugin-API | its opening lines on running LeafPeek name the Controls page |
| `docs/recordings.md` | Recordings | "To collect single pictures": the page's Capture as well as the overlay's |
| `docs/compatibility.md` | Compatibility | the web page's rows name Controls, still untested on both systems until QA |
| `docs/release-notes/upcoming/<item's folder>.md` | User-Visible | what players get |
| `docs/capabilities/`, `docs/taxonomy/web-app` | | as `../capabilities.yaml` says, with the `tcw:capabilities-create` and `tcw:taxonomy-create` skills |

`examples/web_page.py` does not change: it runs with the overlay, whose settings window has the controls. `CONTRIBUTING.md` and `AGENTS.md`
do not change.

- **Done when:** `tcw validate` passes, and a search of the documents for "Capture button" and "settings window" finds no sentence that
  says these controls are on the overlay only.

### 9. All checks

- In a worktree whose `node_modules` is links to the main tree's packages, `npm run check:next` cannot find Next.js, as Turbopack follows no
  link out of its root. Run it in a copy of the tree with the packages copied in.
- `tools/test.py`, `npm test`, `npm run check:next`, `leafpeek check-rules leafpeek/`, `tcw validate`.
- `git diff main -- leafpeek/platform pyproject.toml package-lock.json` is empty (C23).

## Where each criterion is covered

| Criterion | Step | Criterion | Step |
|---|---|---|---|
| C1, C4 | 3 | C13, C16 to C20, C22 | 6 |
| C2, C5 | 1, 3 | C14, C15 | 7 |
| C3, C6, C7, C12 | 1 | C21 | 6, 7 |
| C8, C9 | 2 | C23 | 9 |
| C10 | 4, 5 | C11 | 1, 3, 4 |

## Verification that tests cannot do

- That Finder, Explorer and the text editor open in front of the browser: QA steps 2 and 4, on both systems.
- What a capture shows of a game that is partly or fully covered, on the Mac, and in full screen: QA step 2.
- How the page looks, and its focus ring as drawn: QA steps 1 and 6.
- A real second computer: QA step 8.

The QA plan is the spec's last section. It still has to be posted as the item's comment.
