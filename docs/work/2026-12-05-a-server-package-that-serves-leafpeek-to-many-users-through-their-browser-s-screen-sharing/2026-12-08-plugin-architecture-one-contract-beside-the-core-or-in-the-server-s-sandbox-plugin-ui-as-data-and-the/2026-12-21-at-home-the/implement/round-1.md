# Implement round 1: steps 1 to 7, and the documents for them

Branch `home-overlay`, worktree `.claude/worktrees/home-overlay`. Built on 2026-12-21, unattended. Step 8 waits for part A,
step 10 for the Windows PC; this round answers no rejection (it is the first).

## What was done, step by step

1. **The address** (`leafpeek/tools/overlay_sources.py`, `app_address`). Takes `A.B.C.D[:PORT]` with or without `http://` and
   a last `/`; 8770 by default; `localhost` becomes `127.0.0.1`. Refuses a name, an address off the home network, IPv6,
   `https://`, a bad port, and anything after the address, each with the plan's one line.
2. **`Connected` through a `Source`** (`leafpeek/tools/overlay.py`). `Source` and `Lines` (standard input and output, today's
   behaviour moved) in `overlay_sources.py`. `Connected` takes a source or lines as before, so its three existing callers are
   unchanged; it has `start`, `close`, `read` and a `handed` hook. `Screen.report(text, tone)` (`leafpeek/host/screen.py`).
3. **`AppSource`**: `GET /view` every `host.INTERVAL`, a view handed only when its text changes; messages posted in order to
   `/send` from a thread of their own with `Host` (always with the port) and `Origin`; a 400 is logged and shown; only the
   display message types are sent. `close` cuts off questions under way (`socket.shutdown`).
4. **Lost and found again**: the states connecting, reading, lost and refused; waits of 1, 2, 4, then 5 seconds; the reasons
   worded for `browser-app`; each notice printed and logged once, and "answers again" on recovery; the dock alone while lost
   or refused; the cards without shapes when `reading.state` is not `reading`; messages dropped while not reading.
5. **`AppTargets`** (`leafpeek/host/targets.py`): Configure opens `http://<address>/#/settings/<owner>`, the owner encoded as
   `encodeURIComponent` does; the rest as `RemoteTargets`.
6. **`--app ADDRESS`**: the address is checked first; a refusal prints one line and exits 1 before anything is made.
7. **The development line**: `Trips`, printed and logged once a minute with `LEAFPEEK_DEVELOPMENT=1` (only `1`).
9. **Documents, the parts for steps 1 to 7**: `docs/displays.md` (a part "From `browser-app` on another computer at home", the
   third command, who is let in, the Mac permission for the reverse setup); `docs/design.md` (section 2's sentence, 12.8's
   paragraph, a dated review-history line); `docs/compatibility.md` (the `--app` row, Untested); `README.md` ("The others");
   the release note; the capability records below.

## Test result

Run just now from the worktree with the main tree's Python:

- `pytest -n 2` on `tests/test_overlay_app.py` (new, 59 tests), `tests/test_targets.py` (one test added), and the files the
  change touches or that use `Connected` and `Screen`: `test_settings_window_tools.py`, `test_host.py`, `test_logs.py`,
  `test_overlay.py`, `test_overlay_layout.py`, `test_no_fixed_sleeps.py`, `test_version.py`: **388 passed, 1 skipped**.
  Their timing tests in one process: 1 passed, 2 skipped.
- Each new test was seen failing first (the module or name missing). Two were also broken on purpose after passing: the
  lost-connection test with the dock-only drawing turned off, and the setting-while-lost test with `Screen`'s old clock.
- `leafpeek check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors, 0 warnings.
- The full suite was not run (the orchestrator runs it).

## What the plan or spec got wrong

- **`SENT_KEPT` did not use `Screen`'s clock**: `_value` and `_set` read `time.monotonic`, so the plan's "moved past, not
  waited" could not work. They now use the clock `Screen` already takes (the only change to `Screen` beyond `report`).
- **`Connected.close` cannot wait for standard input**: a read of standard input cannot be cut off, so joining it would hold
  Close overlay for 6 seconds. Only a source that says it stops (`AppSource`) is waited for.
- **`ended` after a refusal**: the plan has `run` return after a 403. `ended` stays False so that the overlay keeps showing
  the 403 notice; only `Lines` sets it.
- **An answer HTTP cannot read** (a server that does not speak HTTP) is "not as LeafPeek's page does", not the error's own text.
- **The first view after a loss is always handed**, even with the same text, so that recovery is seen as a new view.

## Records changed

- New `tools/browser-share/home-network/overlay`, Partial, Subject overlay, frame-streaming, web-app. Its Gaps include "not
  yet tried on the Windows PC" and the title-bar offset until part A; step 8 and step 10 remove or change them.
- `tools/browser-share/home-network`: its description names the overlay as the third program.
- `apps/overlay`: the Gaps' first sentence excepts `browser-app` on the home network.

## What is left

- **Step 8** (needs part A merged into `main`): merge `main`; add the source's notices to part A's in `Connected._draw`;
  check spec D6's four points and write which code holds each; the outcome tests the plan describes.
- **Step 9, after step 8**: remove the title-bar sentence from the capability's Gaps and the compatibility row; describe the
  whole-screen notice and the lining up in `docs/displays.md`'s new part once part A's code is there.
- **Step 10**: the Windows checks and the owner's QA scenario 5, below. Their results set the compatibility row's marks,
  the capability's Status and Gaps, and the delay.

## For step 10: what the Windows session and the owner must do

After step 8, with this branch on the PC and the Mac, the game open on the PC with the owner's leave, development mode on both.
`<MAC>` is the Mac's home address. The Mac's commands are run by the Mac session.

1. Share the game's window from Chrome on the PC as `docs/displays.md` says (today `leafpeek browser-share --network <MAC>`).
2. Mac: `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek browser-app --share <PC>:8772 --network`.
3. PC: `$env:LEAFPEEK_DEVELOPMENT=1; .venv\Scripts\leafpeek overlay --app http://<MAC>:8770`. Expect the dock and cards within 5 s.
4. Turn the Debugger on from the overlay: the Mac's page shows it on within 3 s; on a screenshot (kept outside the
   repository) each box edge is within 2 pixels of the status bar and the minimap.
5. Repeat 4 in the game's own full-screen setting (borderless); then share the whole screen: part A's notice, no shapes.
6. Press Configure for the Debugger: Chrome on the PC opens `http://<MAC>:8770/#/settings/debugger`.
7. Mac: Ctrl+C on `browser-app`. Within 5 s on the PC: no cards or shapes, "Reconnecting to LeafPeek at <MAC>:8770:" with
   "nothing answers on that port" or "closed the connection without answering". Start it again: drawings back within 10 s.
8. Mac: start `browser-app` without `--network`: "nothing answers on that port"; then back as in 2.
9. Compare `reading.per_second` on the Mac's page and the Debugger's inventory names with the overlay off and on, a minute each.
10. With the owner at the PC (QA scenario 5): record the PC's screen at 60 frames a second outside the repository; the owner
    opens and closes the inventory ten times, then rests the pointer on four rows of a player shop; count frames from the
    panel to the Debugger's box, and from the description to the Market Analyzer's mark; write the median and largest in
    milliseconds with the overlay's last development lines; delete the recording.
11. `.venv\Scripts\leafpeek overlay --app pc.local:8770` prints the name refusal and exits 1.

## Assumptions (the owner has not answered; built to the spec's and plan's own choices)

- Spec 1: `--app ADDRESS`, typed for each run, not saved.
- Spec 2: a plain `GET /view` every 0.1 s, redrawn on a change; `browser-app` unchanged; no new package.
- Spec 3: `--network` unchanged; the overlay gets what its computer's browser gets.
- Spec 4: waits of 1, 2, 4, then 5 s.
- Spec 5: the delay measured once, from a screen recording deleted after counting; no time stamps in the view.
- Spec 6: Configure opens `browser-app`'s settings page; Open logs keeps its sentence.
- Spec 7: messages and settings changed while lost are dropped, not sent later.
- Spec 8: plain HTTP only, to this computer or a home address.
- Plan 1: the owner's checks are one QA session with the Windows session, not a collection task.
- Plan 2: steps 1 to 7 built before part A; the merge waits for it.
- Plan 3: only `127.0.0.1` and `localhost` of this computer's addresses; nothing after the address; the lines as worded.
- Plan 4: message types outside the display set are dropped and logged.
