# Spec: at home, the overlay on the game's computer draws what `browser-app` on another computer reads

The home step before part C (`2026-12-15-the-overlay`): `leafpeek overlay` connects to `leafpeek browser-app` on another
computer of the home network, at an address the player types, and draws its view on the game. Written unattended on
2026-12-21, revised after review round 1; every open question decided here is under "For the owner to confirm".

## Capability changes

| Capability | Change |
|---|---|
| `tools/browser-share/home-network/overlay` (new) | As the owner, I can run only the share and the overlay on the game's computer, give the overlay the address `browser-app` printed on my other computer, and see my plugins drawn on the game, with a notice while the connection is lost. |
| `tools/browser-share/home-network` | changed: its description names the overlay as the third program of the home setup. |
| `apps/overlay` | changed: the gap "With a host on another computer, the developer brings the connection" now excepts `browser-app` on the home network. |

`apps/displays` does not change: the view and `browser-app`'s page stay as they are. No taxonomy change: "overlay",
"frame-streaming" and "web-app" cover it.

## Problem

1. **Nothing connects the overlay over a network.** `leafpeek overlay` reads views only on standard input and writes
   messages on standard output (`leafpeek/tools/overlay.py:66-68`, `Connected` at `:26-63`); docs/displays.md, "The
   overlay for a host somewhere else", leaves the connection to the developer, and so does the `apps/overlay` capability's
   gap. The owner's home setup (game and Chrome on the PC, `browser-app` on the Mac) therefore shows plugins only on a web page.
2. **`browser-app` already serves what a display needs**, but only to a browser: the view at `GET /view`
   (`leafpeek/host/web_page.py:90-91`) and messages at `POST /send` (`:134-149`), to this computer and the computers
   `--network` lets in (`leafpeek/host/quiet_server.py:188-197`). The web page asks for the view 200 ms after each answer
   (`web/library/src/connection/polling.ts:21`), which adds up to 200 ms to every drawing.
3. **Drawings would sit below what they mark.** `Connected` stretches the shared picture over the game's drawing area
   (`overlay.py:35` passes `picture`; `leafpeek/overlay.py:325-329`), but Chrome's picture includes the title bar. Part A
   (`2026-12-15-the-game-s`) fixes this; this item is blocked by it.
4. **Nobody knows the delay.** The parent measured "a bit over one second" by eye on the Mac (parent spec, "Delay");
   the faster-share item measures up to the engine only (its spec, D6). Nothing measures the whole way to the overlay.

## Goals

1. `leafpeek overlay --app ADDRESS` on the game's computer draws `browser-app`'s view on the game, on Windows with the
   core on the Mac, and the other way round.
2. Its buttons work as beside a remote core today; Configure opens `browser-app`'s settings page in this computer's browser.
3. A lost connection hides what would mark the wrong place, says so, and recovers by itself.
4. The delay from the game changing to the overlay's drawing changing is measured once on the PC and written down.
5. No new package, no change to `browser-app` or the view, nothing more read of the game.

## Non-goals

- Pairing, sign-in, tokens, WebSocket, HTTPS to a server: part C.
- Where the game sits in a browser's picture: part A, used as it lands.
- How pictures are shared and their pace: the faster-share, away-pace and HTTPS one-page items.
- The overlay's redesign (dock, cards, notices); this item uses whatever notice line or stack exists when it lands.
- Saving the address between runs, or typing it in the overlay (the overlay never takes the keyboard).
- A clock stamp carried with each picture to time every drawing; the delay is measured once from a screen recording (D8).

## Design

### D1. The address: `leafpeek overlay --app ADDRESS`, for that run only

- `ADDRESS` is `A.B.C.D[:PORT]`, with or without a leading `http://` and a trailing `/`, so the line `browser-app`
  prints can be pasted; the port defaults to 8770. `A.B.C.D` is `127.0.0.1`, `localhost` (turned into `127.0.0.1` before
  connecting, so no name is looked up), or a home-network address as `home_address` takes it (`quiet_server.py:37-41`).
- Anything else stops the command with one line and exit code 1, before any window opens: a name ("give the number
  address that browser-app printed", since `browser-app` answers 403 to names, home-network spec D4), an address off the
  home network, IPv6, `https://` ("not yet: the HTTPS one-page item"), port 0, or a port above 65535
  (`ports.out_of_range`, `leafpeek/tools/ports.py:9-14`, which lets 0 through, so the overlay checks 0 itself).
- Without `--app`, `leafpeek overlay` reads standard input exactly as now.

### D2. The connection: `browser-app`'s own HTTP, unchanged

- **Views: a plain `GET /view` every `host.INTERVAL`** (0.1 s, `leafpeek/host/host.py:29`), the next question 0.1 s after
  each answer, waiting on an event that closing the overlay sets. The overlay redraws only when the answer's text differs
  from the last one drawn. Nothing is added to `browser-app`.
- Not a long poll: the view changes at least once a second while a status-bar value is not current (ages in whole seconds,
  `host.py:250-259`) and with most pictures, so a long poll would answer about as often. 0.1 s, not the page's 200 ms.
- **Messages:** `POST /send` with the JSON message and `Origin: http://<A.B.C.D>:<port>`. The overlay writes `Host:
  <A.B.C.D>:<port>` itself, always with the port, since `own_host` needs the port (`quiet_server.py:94-99`) and `own_post`
  compares `Origin` with `Host` (`:102-107`). Messages go in order from a thread of their own; `400` writes the host's
  sentence in `overlay.log` and shows it as a notice for 10 seconds.
- **Package:** none (`http.client`, `threading`). `Connected` takes a source of views and a sender (standard input and
  output, or this HTTP pair), so part C adds a WebSocket source without touching the drawing.

### D3. What it may send and receive (design section 2)

- **Receives** only views. It ignores `data` and every key it does not know (parent, "Displays ignore what they do not know").
- **Sends** only the display messages `Screen` already sends: `click`, `page`, `turn`, `setting`, `text_size`. Never
  `input`, pictures or values. `browser-app`'s host refuses `local` settings anyway (`host.py:309-316`).
- **Reads** nothing of the game but its window's place, and the pointer's place for card fading, as now (design 2).
- **Reaches** only the address typed. Plain HTTP goes only to this computer or a home-network address (D1).
- Design section 2 gains one sentence beside the home-network paragraph saying so. No platform or dependency change, so
  no person's review beyond the usual.

### D4. How `browser-app` lets it in: the `--network` rule, unchanged

The overlay runs on the computer `--share` names, which `browser-app --network` already lets in (`quiet_server.py:56-60`,
home-network spec D6), so no option changes. An overlay on a third computer needs its address after `--network`, as its
browser would, and gets no more than that browser; docs/displays.md says so in "What they can do".

### D5. Lost and found again: what the player sees

| State | Drawn | Notice (warning tone unless said) |
|---|---|---|
| Before the first view | the dock at interface scale 1 (`Screen.scale` starts at 1, `leafpeek/host/screen.py:122`, until a view's `scale`, `:363`), no cards, no shapes | "Connecting to LeafPeek at `<address>`" (info) |
| Views arrive | everything, placed by part A | none of its own |
| A question fails: refused, closed, no answer in 5 s, or not LeafPeek's page | the dock only | "Reconnecting to LeafPeek at `<address>`: `<reason>`" |
| `403` | the dock only | "LeafPeek at `<address>` refused this overlay (403). Give --app the number address browser-app printed." It does not ask again until started again, as `SharedInput` does (`browser_share.py:296-298`). |
| Views arrive but `reading.state` is not `reading` | cards, no shapes | the host's own notice, already in the view |

- Asking again after a failure waits 1, 2, 4, then 5 seconds each time, on the same closing event; the first view resets
  it. Part C keeps its own cap of 30 s for a public server.
- The reasons follow `browser_share.why` (`:178-212`), worded for `browser-app`: "nothing answers on that port…"; "it
  closed the connection without answering: it was stopped, or it does not let this computer in (… --network and this
  computer's address)"; "no answer in 5 seconds … firewall"; "finds no way to that address … allow Local Network"; "it
  answered, but not as LeafPeek's page does". Each is printed and logged once per change, and "… answers again." on recovery.
- A message made while the connection is lost (a click, a setting) is dropped and logged, not kept: the drawing may no
  longer be right. The settings window shows the host's value again with the next view.
- Shapes are hidden without pictures only with `--app` (`Connected` with the HTTP source), because the plugins' last
  shapes mark where things were. `leafpeek overlay` from standard input and `leafpeek run` draw as today.

### D6. Drawings in the right place: what this item needs from part A

Part A must land, with these four things, before step 8 of this item's plan and before this item is merged; the steps
before that can be built first (corrected while planning). A comment on part A lists them.

1. **`share` in `browser-app`'s view**, on the `browser-share` → `SharedInput` → `Host(browser=True)` route
   (`leafpeek/tools/browser_app.py:41-47`), not only the server's: the share page sends `displaySurface`, and the view says
   `{"surface": …}`.
2. **`GameWindow.frame`** on Windows (`DWMWA_EXTENDED_FRAME_BOUNDS`) as well as on the Mac.
3. **The placement table inside `Overlay` or `Connected`**, which `leafpeek overlay` uses: it is the only caller that
   passes `picture` today (`tools/overlay.py:35`; `leafpeek run` does not, `run.py:119`). Its notices go through
   `Screen.shapes(view, notices=…)`, the same way D5's do.
4. **Part A's rule for a `monitor` or `unknown` share** (its comment of 2026-12-19: only the dock, no chips, no cards).

This item adds no mapping of its own. If Chrome's picture on Windows is not the visible frame, a window share there draws
nothing and says so (parent, "If the Windows check fails"); this item's check records it and its capability's gap says so.

### D7. What assumes a core beside the overlay (the sweep)

Swept: the built-in plugins (`leafpeek/plugins/`), the Development plugin, `Screen`, `leafpeek/host/targets.py`, `settings.yaml`.

- **Configure**: `RemoteTargets` says "The settings are on the computer that runs LeafPeek's core." (`targets.py:16,54-58`).
  With `--app` a third class, `AppTargets(address)`, opens `http://<address>/#/settings/<owner>` in this computer's
  browser, the web app's route (`web/library/src/pages/routes.ts:27-31`); the page answers there since this computer is let in.
- **Open logs, View screenshots, Capture** stay as for a remote core; **Close overlay** ends only this program
  (`screen.py:506-509`); **`local` settings** are absent from `browser-app`'s declarations; **text widths and the pointer**
  are measured on the game's computer already (`tools/overlay.py:37`).
- **The Development plugin** is not in `browser-app` (only `leafpeek run` with `LEAFPEEK_DEVELOPMENT=1` finds it,
  `host.py:83-86`), so its report and task buttons are not on this overlay: development collection keeps using `leafpeek run`.
- **Drawings that follow the pointer** trail it by the delay (D8): the Market Analyzer's verdict beside a hovered shop
  row (`market_analyzer/main.py:259-292`) and the Debugger's covered slots. Nothing else assumes the core's computer.

### D8. The delay, measured once

- **No new fields** in the view or `X-About`. **Windows check 10 measures it**: the PC's screen is recorded at 60 frames
  a second while the owner opens and closes a panel the Debugger outlines, ten times, and the frames from the panel
  appearing to the Debugger's box appearing are counted (about 17 ms each); the median and largest go in the QA notes and
  docs/compatibility.md. The recording stays on the PC outside the repository and is deleted after counting (it shows players).
- **The overlay's development line** (`LEAFPEEK_DEVELOPMENT=1`, printed and in `overlay.log`), once a minute: its request
  trip (median, 90th percentile) and views drawn a second. With faster-share merged, `browser-app`'s line gives the rest.
- Expected at 2 pictures a second: about 310 ms to the engine, up to 100 ms for plugins and the next question, 10 ms of
  trip, up to 100 ms to the next drawing, plus 250 (half the gap between pictures, faster-share D6): 0.6 to 0.8 s.

### D9. Documents

- docs/displays.md: "The overlay for a host somewhere else" gains `--app` (the address, what is drawn when lost, Configure);
  "From another computer on the home network" gains the third command and the reverse setup's permissions.
- docs/design.md: section 2's sentence (D3); 12.8 names `--app`.
- docs/compatibility.md: a row "The overlay on the game's computer, LeafPeek on another (`--app`)" under the browser's
  table, with what the Windows check found and the delay. The capability records of "Capability changes".

### What carries over to part C

The source/sender split (D2); the message set (D3); D5's states and notices, and hiding shapes without pictures; `AppTargets`'
pattern (C opens `<server>/settings`). Part C's Open logs differs: it opens the server's `/logs` page (its comment of
2026-12-20), where this item keeps the remote core's sentence. Not carried: asking every 0.1 s, and plain HTTP.

## Acceptance criteria

**Tests** (fake canvas and fake game as in `tests/test_settings_window_tools.py:157`; a real `web_page` server on port 0
at 127.0.0.1 with a fake host; every wait on an event, with a time limit that fails):

1. `--app`: `192.168.1.20`, `192.168.1.20:8770`, `http://192.168.1.20:8770/`, `127.0.0.1:9000` and `localhost` are
   taken (port 8770 where none is given; `localhost` becomes `127.0.0.1`); `pc.local:8770`, `8.8.8.8`, `[::1]:8770`,
   `https://192.168.1.20:8770`, `192.168.1.20:0` and `192.168.1.20:70000` each print one line and exit 1, and no
   connection is made (a server that counts connections sees 0).
2. Through the server: the first view is drawn; a view the test changes is drawn within 1 s; the same text again draws
   nothing new (the fake canvas counts drawings). A press on a plugin's button makes the
   fake host's `send` receive `{"type": "click", …}` with `Host: 127.0.0.1:<port>` and `Origin: http://127.0.0.1:<port>`;
   a refused message logs the host's sentence and shows it as a notice while drawing continues; a `/send` that never
   answers does not stop the next view being drawn.
3. Lost: after `server.shutdown()` and `server.server_close()`, the next drawing has no card and no plugin shape and has
   the "Reconnecting … nothing answers on that port" notice; a server started again on the same port brings the drawings
   back with no restart; the waits between questions are 1, 2, 4, 5, 5 s (on a fake clock). A setting changed while lost
   is not sent, and the settings window shows the host's value with the next view.
4. A server answering 403 stops the questions after one, with the 403 notice; 200 with text that is not a view gives "not
   as LeafPeek's page does"; one that accepts and closes without answering gives "closed the connection without answering".
5. Before the first view the dock at scale 1 (or the toolbar) and "Connecting to LeafPeek at …" are drawn. With `--app` a
   view whose `reading.state` is `no_picture` draws cards and no shapes; from standard input it draws its shapes as today.
6. Configure with `--app` opens `http://<address>/#/settings/<owner>` (fake opener) for the core and for a plugin
   (percent-encoded name); Open logs and the last button say what they say for a remote core today.
7. The minute line from fake trips gives the right median, 90th percentile and views drawn a second; without
   `LEAFPEEK_DEVELOPMENT` nothing is printed.
8. `pyproject.toml`'s dependencies are unchanged; neither `leafpeek/host/web_page.py` nor `leafpeek/tools/browser_app.py`
   changes for this item; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` and the full suite pass.

**Checks on the Windows PC** (the Windows session; the game open on the PC with the owner's leave; `<MAC>` is the Mac's
home address, for example `192.168.84.62`; the Mac's commands are run by the Mac session). Each result goes in the item's
QA notes and docs/compatibility.md.

1. Share the game's window from Chrome on the PC to the Mac as docs/displays.md says when the checks run.
2. Mac: `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek browser-app` with `--network` and the share, as docs/displays.md says.
3. PC: `$env:LEAFPEEK_DEVELOPMENT=1; .venv\Scripts\leafpeek overlay --app http://<MAC>:8770`. Expected: within 5 s the
   dock and the plugins' cards are on the game.
4. Turn the Debugger on from the overlay. Expected: within 3 s the Mac's page shows it on; on a screenshot of the PC's
   screen (kept outside the repository) each box edge is within 2 pixels of the status bar and minimap.
5. Repeat 4 with the game in its own full-screen setting (a borderless window, docs/compatibility.md), then share the whole
   screen instead of the window: part A's notice, no shapes.
6. Press Configure for the Debugger. Expected: Chrome on the PC opens http://<MAC>:8770/#/settings/debugger.
7. Mac: Ctrl+C on `browser-app`. Expected on the PC within 5 s: no cards or shapes, "Reconnecting to LeafPeek at
   <MAC>:8770:" with "nothing answers on that port" or "closed the connection without answering", either first. Start it
   again (step 2): drawings back within 10 s, overlay not restarted.
8. Mac: start `browser-app` without `--network`. Expected: "nothing answers on that port" (it listens on 127.0.0.1 only,
   `quiet_server.py:19,211-215`); then as in step 2. The "closed" reason for a computer not let in is test 4 only.
9. Compare `reading.per_second` on the Mac's page and the Debugger's inventory names with the overlay off and on, one
   minute each. Expected: no drop.
10. The delay (D8), with the owner at the PC: record the screen at 60 frames a second while the owner opens and closes a
    panel ten times; count the frames; record the median and the largest; delete the recording. Copy the overlay's last
    minute lines and `browser-app`'s faster-share lines (if merged).
11. `.venv\Scripts\leafpeek overlay --app pc.local:8770` prints the name refusal and exits.

Pointer-following drawings in a player shop need the owner playing. They are measured in the same screen recording as
check 10 (QA scenario 5), not by a collection task: a task's results are LeafPeek's own recordings, of the game's window
alone, which never show the overlay (corrected while planning; the plan's step 10). The reverse setup
(game on the Mac) is optional: the same steps with the roles swapped.

## Risks

- **No password on the home network**, as for the page: a device taking the PC's address can send the page's messages
  (not draw on the game), as home-network spec D6 already allows.
- **Part A on Windows may not line up** (the frame is not what Chrome captures): then no drawings for a window share on
  Windows until part A's follow-up; the check records it.
- **The HTTPS one-page item.** Neither blocks the other; whichever lands second adapts. If HTTPS lands first, `--app` takes
  `https://` with its home certificate through `ssl` (standard library); the Windows checks defer to docs/displays.md.
- **Pointer-following drawings trail** by 0.6 to 0.8 s at 2 pictures a second (D8).
- **Ten questions a second** each build the whole view (`web_page.py:90-91`); Windows check 9 looks for a drop.

## Review round 1

- Codex 1 (a waiting long poll is not woken at shutdown): no longer applies; the long poll is gone (D2), so nothing waits.
- Codex 2 to 8: no defect. Notes: D7 names `leafpeek/host/targets.py`; D6's four conditions are checked when part A lands.
- M1 (a long poll answers about as often as a poll): D2 is a plain `GET /view` every `host.INTERVAL`, redrawing on a
  change; `/view?after`, `X-View`, `304` and the old test 2 are gone; Goal 5 holds.
- M2 (`taken_at`, `picture_taken_at`): dropped; D8 measures the delay once by a 60-frames-a-second recording (check 10).
- M3 (hiding shapes for every overlay): limited to `--app` (D5, test 5); the old confirm item 5 is dropped.
- M4 (order with the HTTPS one-page item): no blocker either way (Risks); the Windows checks 1 and 2 defer to docs/displays.md.
- M5 (criteria): check 8 expects "nothing answers"; the "closed" reason is test 4 only; test 3 calls `server_close()`.
- M6 (part A): a comment on part A lists what D6 needs.
- Notes: the dock's scale before the first view (D5); `Host` always with its port, port 0 refused, `localhost` turned
  into `127.0.0.1` (D1, D2); check 7 takes either reason; check 5 uses the game's own full screen; the
  `browser_share.py:215-229` citation went with the long poll; a setting changed while lost (D5); part C's Open logs.

## For the owner to confirm

1. The option is `--app ADDRESS`, typed for each run and not saved (part C's `--server` is saved after pairing).
2. The overlay asks plain `GET /view` every 0.1 s and redraws on a change; `browser-app` is unchanged; no new package.
3. `--network` is unchanged: the share's computer is already let in, and the overlay gets what its browser gets.
4. Asking again waits 1, 2, 4, then 5 s at home (part C: up to 30 s).
5. The delay is measured once, by a screen recording on the PC deleted after counting; the view gains no time stamps.
6. Configure opens `browser-app`'s settings page in the game computer's browser; Open logs keeps its sentence.
7. Messages and settings changed while the connection is lost are dropped, not sent later.
8. Plain HTTP only, to this computer or a home address; `https://` comes with the HTTPS one-page item, whichever is second.
