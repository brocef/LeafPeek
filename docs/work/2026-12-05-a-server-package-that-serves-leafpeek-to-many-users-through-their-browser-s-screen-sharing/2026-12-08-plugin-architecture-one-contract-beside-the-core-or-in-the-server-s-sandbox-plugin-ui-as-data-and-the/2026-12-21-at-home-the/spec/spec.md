# Spec: at home, the overlay on the game's computer draws what `browser-app` on another computer reads

The home step before part C (`2026-12-15-the-overlay`): `leafpeek overlay` connects to `leafpeek browser-app` on another
computer of the home network, at an address the player types, and draws its view on the game. Written unattended on
2026-12-21; every open question was decided here and is listed under "For the owner to confirm".

## Capability changes

| Capability | Change |
|---|---|
| `tools/browser-share/home-network/overlay` (new) | As the owner, I can run only the share and the overlay on the game's computer, give the overlay the address `browser-app` printed on my other computer, and see my plugins drawn on the game, with a notice while the connection is lost. |
| `tools/browser-share/home-network` | changed: its description names the overlay as the third program of the home setup. |
| `apps/overlay` | changed: the gap "With a host on another computer, the developer brings the connection" now excepts `browser-app` on the home network. |
| `apps/displays` | changed: the view gains `picture_taken_at`; `browser-app`'s page answers `/view?after=<tag>` as soon as the view changes. |

No taxonomy change: "overlay", "frame-streaming" and "web-app" cover it.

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
   the faster-share item measures up to the engine only (its spec, D6, on branch `faster-share`). The share page and the
   overlay both run on the game's computer, so one clock can time the whole way; nothing does yet.

## Goals

1. `leafpeek overlay --app ADDRESS` on the game's computer draws `browser-app`'s view on the game, on Windows with the
   core on the Mac, and the other way round.
2. Its buttons work as beside a remote core today; Configure opens `browser-app`'s settings page in this computer's browser.
3. A lost connection hides what would mark the wrong place, says so, and recovers by itself.
4. The delay from Chrome taking a picture to the overlay drawing it is measured on one clock and written down.
5. No new package, no new way into `browser-app`, nothing more read of the game.

## Non-goals

- Pairing, sign-in, tokens, WebSocket, HTTPS to a server: part C.
- Where the game sits in a browser's picture: part A, used as it lands.
- How pictures are shared and their pace: the faster-share, away-pace and HTTPS one-page items.
- The overlay's redesign (dock, cards, notices); this item uses whatever notice line or stack exists when it lands.
- Saving the address between runs, or typing it in the overlay (the overlay never takes the keyboard).

## Design

### D1. The address: `leafpeek overlay --app ADDRESS`, for that run only

- `ADDRESS` is `A.B.C.D[:PORT]`, with or without a leading `http://` and a trailing `/`, so the line `browser-app`
  prints can be pasted. The port defaults to 8770, `browser-app`'s own. `A.B.C.D` is `127.0.0.1`, `localhost`, or a
  home-network address as `quiet_server.home_address` takes it (`quiet_server.py:37-41`).
- Anything else stops the command with one line and exit code 1, before any window opens: a name ("give the number
  address that browser-app printed", since `browser-app` answers 403 to names, home-network spec D4), an address off the
  home network, IPv6, `https://` ("not yet: the HTTPS one-page item"), a port outside 0 to 65535 (`ports.out_of_range`).
- Without `--app`, `leafpeek overlay` reads standard input exactly as now.

### D2. The connection: `browser-app`'s own HTTP, with one addition

- **Views: a long poll.** `GET /view?after=<tag>`: `browser-app` answers at once with the view when its tag differs,
  otherwise as soon as the view changes, and after `WAIT` (2 s, as `browser_share.py:37`) with `304` and no body. The tag
  is the first 16 hex digits of the SHA-256 of the view's JSON text, sent in an `X-View` header. While waiting, the
  handler compares the view at the host's own pace (`host.INTERVAL`, 0.1 s), as `host-process` writes views
  (`leafpeek/host/process.py:189-203`); the wait ends at once when the server shuts down. Plain `GET /view` is unchanged,
  so the web page and its tests are untouched. The `idle` limit does not apply to a handler that has not begun to answer
  (`quiet_server.py:141-145`).
- Why a long poll rather than asking every 200 ms like the web page: a drawing then waits at most 0.1 s at `browser-app`,
  not 0.2 s plus a trip, and nothing is asked while nothing changes. It is the same pattern as `browser-share`'s
  `/latest?after=` (`browser_share.py:215-229`).
- **Messages:** `POST /send` with the JSON message, `Origin: http://<address>` and the `Host` that `http.client` writes
  from the same address, so `own_post` takes it (`quiet_server.py:102-107`). Messages go in order from one thread of
  their own, so a slow answer never holds up drawing; `400` writes the host's sentence in `overlay.log` and shows it as a
  notice for 10 seconds. A message made while the connection is lost is dropped and logged, not kept: it was a click on a
  drawing that may no longer be right.
- **Package:** none. `http.client`, `hashlib` and `threading` from the standard library; `pyproject.toml` is unchanged.
  `Connected` takes a source of views and a sender (standard input and output, or this HTTP pair), so part C adds a
  WebSocket source without touching the drawing.

### D3. What it may send and receive (design section 2)

- **Receives** only views. It ignores `data` and every key it does not know (parent, "Displays ignore what they do not know").
- **Sends** only the display messages `Screen` already sends: `click`, `page`, `turn`, `setting`, `text_size`. Never
  `input`, pictures or values. `browser-app`'s host refuses `local` settings anyway (`host.py:309-316`; `settings.yaml`
  marks 8 of the core's settings `local`).
- **Reads** nothing of the game but its window's place, and the pointer's place for card fading, as now (design 2).
- **Reaches** only the address typed. Plain HTTP goes only to this computer or a home-network address (D1).
- Design section 2 gains one sentence beside the home-network paragraph: "`leafpeek overlay --app ADDRESS` connects to
  `browser-app` at a home-network address the player typed, and receives views and sends display messages only, as part C's
  overlay does with a server." No person's review is needed beyond the usual: no platform or dependency change.

### D4. How `browser-app` lets it in: the `--network` rule, unchanged

The overlay runs on the computer `--share` names, and `browser-app --network` already lets that computer in
(`quiet_server.py:56-60`), with the whole page (home-network spec D6). So in the owner's setup no option changes. An
overlay on a third computer needs that computer's address after `--network`, as its browser would. The overlay gets no
more than that computer's browser already gets; docs/displays.md says so in "What they can do".

### D5. Lost and found again: what the player sees

| State | Drawn | Notice (warning tone unless said) |
|---|---|---|
| Before the first view | the dock (or today's toolbar), no cards, no shapes | "Connecting to LeafPeek at `<address>`" (info) |
| Views arrive | everything, placed by part A | none of its own |
| A question fails: refused, closed, no answer in 5 s (`WAIT` + 3), or not LeafPeek's page | the dock only | "Reconnecting to LeafPeek at `<address>`: `<reason>`" |
| `403` | the dock only | "LeafPeek at `<address>` refused this overlay (403). Give --app the number address browser-app printed." It does not ask again until started again, as `SharedInput` does (`browser_share.py:296-298`). |
| Views arrive but `reading.state` is not `reading` | cards, no shapes | the host's own notice, already in the view |

- Asking again after a failure waits 1, 2, 4, then 5 seconds each time, on an event that closing the overlay sets; the
  first view resets it. Part C keeps its own cap of 30 s for a public server.
- The reasons follow `browser_share.why`'s table (`:178-212`), worded for `browser-app`: "nothing answers on that port.
  Is leafpeek browser-app running there?"; "it closed the connection without answering: it was stopped, or it does not let
  this computer in (start browser-app with --network and this computer's address)"; "no answer in 5 seconds … firewall";
  "this computer finds no way to that address … on a Mac, allow Local Network for the terminal"; "it answered, but not as
  LeafPeek's page does". Each is printed and logged once per change, and "LeafPeek at `<address>` answers again." when it
  recovers.
- Shapes are hidden without pictures because the plugins' last shapes mark where things were. This applies to
  `leafpeek overlay` from standard input as well; a view with no `reading` key is drawn as today.

### D6. Drawings in the right place: what this item needs from part A

Part A must land, with these four things, before this item's implement starts:

1. **`share` in `browser-app`'s view**, on the `browser-share` → `SharedInput` → `Host(browser=True)` route
   (`browser_app.py:41-47`), not only the server's: the share page sends `displaySurface`, and the view says
   `{"surface": …}`.
2. **`GameWindow.frame`** on Windows (`DWMWA_EXTENDED_FRAME_BOUNDS`) as well as on the Mac.
3. **The placement table inside `Overlay` or `Connected`**, which `leafpeek overlay` uses: it is the only caller that
   passes `picture` today (`tools/overlay.py:35`; `leafpeek run` does not, `run.py:119`). Its notices go through
   `Screen.shapes(view, notices=…)`, the same way D5's do.
4. **Part A's rule for a `monitor` or `unknown` share** (its comment of 2026-12-19: only the dock, no chips, no cards).

This item adds no mapping of its own. If part A's Windows numbers show Chrome's picture is not the visible frame, a
window share on Windows draws nothing and says so (parent, "If the Windows check fails"); this item's Windows check then
records that and its capability's gap says so.

### D7. What assumes a core beside the overlay (the sweep)

Swept: every built-in plugin (`leafpeek/plugins/`), the Development plugin, `Screen`, `targets.py`, `settings.yaml`.

- **Configure**: `RemoteTargets` says "The settings are on the computer that runs LeafPeek's core." (`targets.py:16,54-58`).
  With `--app` a third class, `AppTargets(address)`, opens `http://<address>/#/settings/<owner>` in this computer's
  browser, the web app's route (`web/library/src/pages/routes.ts:27-31`); the page answers there since this computer is let in.
- **Open logs, View screenshots, Capture**: stay as for a remote core (the logs and captures are on the Mac; no picture here).
- **Shut down**: "Close overlay", ending only this program (`screen.py:506-509`), as now.
- **`local` settings** (data folder, recording, log sizes): absent from `browser-app`'s declarations, so not offered.
- **Text widths and the pointer** are measured and read on the game's computer already (`tools/overlay.py:37`).
- **The Development plugin** is not in `browser-app` (only `leafpeek run` with `LEAFPEEK_DEVELOPMENT=1` finds it,
  `host.py:83-86`), so its report and task buttons are not on this overlay: development collection keeps using `leafpeek run`.
- **Drawings that follow the pointer** trail it by the delay (D8): the Market Analyzer's verdict beside a hovered shop
  row (`market_analyzer/main.py:259-292`) and the Debugger's covered slots. Nothing else in the built-in plugins
  assumes the core's computer.

### D8. The delay, on one clock

- The share page stamps each new picture with `taken_at`, `Date.now()` when its worker reads the frame from Chrome, in
  `X-About` (`browser_share.py:41`, beside the faster-share item's fields). A picture sent again keeps its first stamp.
- `taken_at` travels to the host by the route part A gives `surface`, and the view gains `picture_taken_at`: that number
  for the newest picture, or `null` (the platform layer's own capture, or a share page that sent none).
- The overlay, on the same computer and so the same clock, notes `time.time()` × 1000 − `picture_taken_at` the first
  time it draws a view with a new stamp: the **age at drawing**. It also notes each long poll's **trip**. Ages below 0 or
  above 60 s (a clock that was changed) are left out and counted.
- With `LEAFPEEK_DEVELOPMENT=1` it prints, and writes in `overlay.log`, one line a minute: views drawn a second, the
  median and 90th percentile of the age at drawing and of the trip, and how many were left out.
- **Delay behind the game** = age at drawing + half the gap between pictures (faster-share D6). Today's expectation at
  2 pictures a second: about 310 ms to the engine, up to 100 ms for plugins and the long poll, about 10 ms of trip, up
  to 100 ms to the next drawing, plus 250: roughly 0.6 to 0.8 s. Measured, not promised.

### D9. Documents

- docs/displays.md: "The overlay for a host somewhere else" gains `--app` (the address, what is drawn when lost, Configure);
  "From another computer on the home network" gains the third command and the reverse setup's permissions.
- docs/design.md: section 2's sentence (D3); 12.8 names `--app`.
- docs/compatibility.md: a row "The overlay on the game's computer, LeafPeek on another (`--app`)" under the browser's
  table, with what the Windows check found (CLAUDE.md, "Keeping this current").
- The capability records of "Capability changes".

### What carries over to part C

The source/sender split in `Connected` (D2); the message set and what is never sent (D3); the states and notices of D5
(C changes the address words and the cap); hiding shapes without pictures; `AppTargets`' pattern (C opens
`<server>/settings`); `picture_taken_at` and the minute line, which work wherever the share page and the overlay share a
computer. Not carried: the long poll (C pushes over a WebSocket) and plain HTTP.

## Acceptance criteria

**Tests** (fake canvas and fake game as in `tests/test_settings_window_tools.py:157`; a real `web_page` server on port 0
at 127.0.0.1 with a fake host; every wait on an event, with a time limit that fails):

1. `--app`: `192.168.1.20`, `192.168.1.20:8770`, `http://192.168.1.20:8770/`, `127.0.0.1:9000` and `localhost` are
   taken (port 8770 where none is given); `pc.local:8770`, `8.8.8.8`, `[::1]:8770`, `https://192.168.1.20:8770` and
   `192.168.1.20:70000` each print one line and exit 1, and no connection is made (a server that counts connections sees 0).
2. `/view?after=`: a different tag answers at once with `X-View`; the current tag answers 200 as soon as the fake host's
   view changes (set from the test), and 304 after `WAIT` when it does not; a waiting request ends within 1 s of
   `server.shutdown()`; `GET /view` answers as before (its existing tests unchanged).
3. Through the server: the first view is drawn; a press on a plugin's button makes the fake host's `send` receive
   `{"type": "click", …}`, with `Origin: http://127.0.0.1:<port>`; a refused message logs the host's sentence and shows it
   as a notice while drawing continues; a `/send` that never answers does not stop the next view being drawn.
4. Lost: after `server.shutdown()`, the next drawing has no card and no plugin shape and has the "Reconnecting … nothing
   answers on that port" notice; a server started again on the same port brings the drawings back with no restart; the
   waits between questions are 1, 2, 4, 5, 5 s (on a fake clock).
5. A server answering 403 stops the questions after one, with the 403 notice; one answering 200 with text that is not a
   view gives "not as LeafPeek's page does".
6. Before the first view the dock (or toolbar) and "Connecting to LeafPeek at …" are drawn; a view whose `reading.state`
   is `no_picture` draws cards and no shapes, from standard input too; a view without `reading` draws as today.
7. Configure with `--app` opens `http://<address>/#/settings/<owner>` (fake opener) for the core and for a plugin
   (percent-encoded name); Open logs and the last button say what they say for a remote core today.
8. `picture_taken_at`: a picture through `SharedInput` with `taken_at` puts it in the view; a picture sent again keeps it;
   the platform layer's capture gives `null`. The minute line from fake stamps gives the right median and 90th
   percentile and counts a negative age as left out; without `LEAFPEEK_DEVELOPMENT` nothing is printed.
9. `pyproject.toml`'s dependencies are unchanged; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` and the full
   suite pass.

**Checks on the Windows PC** (the Windows session; the game open on the PC with the owner's leave; `<MAC>` is the Mac's
home address, for example `192.168.84.62`, and `<PC>` the PC's; the Mac's commands are run by the Mac session). Each
result goes in the item's QA notes and docs/compatibility.md.

1. PC, PowerShell, from the LeafPeek folder: `.venv\Scripts\leafpeek browser-share --network <MAC>`; open
   http://127.0.0.1:8772 in Chrome and share the game's window.
2. Mac: `LEAFPEEK_DEVELOPMENT=1 .venv/bin/leafpeek browser-app --share <PC>:8772 --network`; note the address it prints.
3. PC: `$env:LEAFPEEK_DEVELOPMENT=1; .venv\Scripts\leafpeek overlay --app http://<MAC>:8770`. Expected: within 5 s the
   dock and the plugins' cards are on the game.
4. Turn the Debugger on from the overlay's settings window. Expected: within 3 s the Mac's page
   (http://<MAC>:8770, opened on the PC) shows it on; its boxes outline the status bar and minimap. Take a screenshot of
   the PC's screen (kept outside the repository) and measure each box edge against what it marks: within 2 pixels.
5. Repeat 4 with the game in full screen (Alt+Enter), then share the whole screen instead of the window: part A's
   notice, no shapes.
6. Press Configure for the Debugger. Expected: Chrome on the PC opens http://<MAC>:8770/#/settings/debugger.
7. Mac: Ctrl+C on `browser-app`. Expected on the PC within 5 s: no cards or shapes, "Reconnecting to LeafPeek at
   <MAC>:8770: nothing answers on that port…". Start it again (step 2): drawings back within 10 s, overlay not restarted.
8. Mac: start `browser-app` without `--network`. Expected: the "closed the connection without answering" reason. Stop it;
   start it as in step 2.
9. With the overlay on, compare `reading.per_second` on the Mac's page and the Debugger's inventory names with the overlay
   off and on, for one minute each. Expected: no drop (the overlay is not in Chrome's picture of the window).
10. After 5 minutes of play, copy the overlay's last minute lines and the Mac's faster-share lines (if merged).
    Expected: lines present; the median age at drawing is recorded, whatever it is.
11. `.venv\Scripts\leafpeek overlay --app pc.local:8770` prints the name refusal and exits.

Checks that need the owner playing (pointer-following drawings in a player shop) become a collection task in `tasks/`.
The reverse setup (game on the Mac) is optional: the same steps with the roles swapped, the Mac's terminal needing Local Network.

## Risks

- **No password on the home network**, as for the page today: a device that takes the PC's address can draw nothing on
  the game, but can send the page's messages, exactly as home-network spec D6 already allows.
- **Part A on Windows may not line up** (the frame is not what Chrome captures): then no drawings for a window share on
  Windows until part A's follow-up; the check records it.
- **Coupling with the faster-share item** (`X-About`, D8) and the HTTPS one-page item (which moves the share page into
  `browser-app`'s page and HTTPS; `--app` then needs `https://` and the home certificate, through `ssl` from the standard
  library). This item starts from whichever has merged.
- **Pointer-following drawings trail** by 0.6 to 0.8 s at 2 pictures a second (D8).
- **Long polls hold a server thread each** for up to 2 s; one overlay and one page are expected at home.

## For the owner to confirm

1. The option is `--app ADDRESS`, typed for each run and not saved (part C's `--server` is saved after pairing).
2. A long poll `/view?after=` is added to `browser-app`'s page, rather than the overlay asking every 200 ms. No new package.
3. `--network` is unchanged: the share's computer is already let in, and the overlay gets what its browser gets.
4. Asking again waits 1, 2, 4, then 5 s at home (part C: up to 30 s).
5. Shapes are hidden while LeafPeek reads no pictures, for every `leafpeek overlay`, including from standard input.
6. The view gains `picture_taken_at`, and the share page's `X-About` a `taken_at`, for measuring the delay; the minute
   line is printed only in development mode.
7. Configure opens `browser-app`'s settings page in the game computer's browser; Open logs keeps its sentence.
8. Messages made while the connection is lost are dropped, not sent later.
9. Plain HTTP only to this computer or a home-network address; `https://` waits for the HTTPS one-page item.
