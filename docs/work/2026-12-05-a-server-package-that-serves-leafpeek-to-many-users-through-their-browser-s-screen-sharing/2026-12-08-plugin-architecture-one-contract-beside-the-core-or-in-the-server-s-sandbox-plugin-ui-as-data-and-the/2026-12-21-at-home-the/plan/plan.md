# Plan: `leafpeek overlay --app`, the overlay at home drawing what `browser-app` on another computer reads

Follows the spec's decisions D1 to D9 (revised after review round 1). Written unattended on 2026-12-21. Each step names its
test first, a test seen failing before the change, and ends with `.venv/bin/pytest` passing for the files it touches.

## Before part A, and after it

Part A (`2026-12-15-the-game-s`, at request) blocks this item. Its code does not exist yet, so the plan assumes nothing of
it beyond the four things spec D6 lists.

- **Steps 1 to 7 do not need part A.** They can be built and tested on this branch before it lands: the address, the source
  and sender, the lost states, `AppTargets`, the option and the development line.
- **Step 8 needs part A merged into `main`.** It brings `main` into this branch and checks that `--app` draws through part
  A's placement. This item is not merged into `main` before step 8 passes.
- **Step 10's Windows checks 4 and 5 need part A** (drawings lining up); the others could run without it, but are run once,
  after step 8, so the PC tests one build.

This relaxes D6's "before this item's implement starts" to "before step 8 and the merge"; the spec says so now (see
"Spec corrections made while planning").

## Where the code goes

- **New `leafpeek/tools/overlay_sources.py`**: where views come from and where messages go. `Source` (what `Connected`
  uses), `Lines` (standard input and output, as today), `AppSource` (`browser-app` over HTTP), `app_address`, the lost
  reasons, and `Trips` (the development line). Standard library only (`http.client`, `json`, `threading`, `queue`).
- **`leafpeek/tools/overlay.py`**: `Connected` works through a `Source`; the `--app` option.
- **`leafpeek/host/targets.py`**: `AppTargets`.
- **`leafpeek/host/screen.py`**: one public method, `report(text, tone)`.
- **New `tests/test_overlay_app.py`**, and `tests/test_targets.py`.

Nothing changes in `leafpeek/host/web_page.py`, `leafpeek/tools/browser_app.py`, `leafpeek/platform/` or `pyproject.toml`
(spec Goal 5, criterion 8). No change needs a person's review under design section 2.

## How the tests avoid waiting and the network

- **Servers.** A test that needs `browser-app` uses the real `web_page.listen(0)` and `web_page.start(server, host)` at
  127.0.0.1, with a fake host: an object whose `view()` returns a dict the test sets, and whose `send(message)` puts the
  message on a `queue.SimpleQueue` and raises `ValueError(text)` when the test asks it to refuse. Teardown calls
  `server.shutdown()` and `server.server_close()`. No test binds `0.0.0.0`.
- **Other answers** (403, 200 that is not a view, a connection closed without an answer, a `/send` that never answers) come
  from small servers in the test file, bound to 127.0.0.1 port 0. One that never answers waits on a `threading.Event` that
  the test sets before closing, so its connection ends and no thread is left running (the conftest's 5-second check).
- **Fake waits.** `AppSource` takes `wait: Callable[[float], bool]` (default: its closing event's `wait`). Tests give a
  recorder that writes down each number of seconds and returns at once, until the test's list is used up, and then blocks
  on an Event the test sets. So 0.1, 1, 2, 4 and 5 seconds are checked as numbers, never waited.
- **Fake clocks.** `AppSource` and `Trips` take `clock` (default `time.monotonic`); `Connected` passes its own `clock` to
  `Screen` (it already takes one), so `SENT_KEPT` and `REPORT_KEPT` are moved past, not waited.
- **Waiting for a view.** `Connected` calls a `handed` hook each time the source gives it a new view; the test waits on an
  Event that hook sets (`waiting.held`, 10 s limit that fails). Then the test calls `connected.overlay.step(0)` and reads
  the fake canvas (`Remembering` from `tests/test_overlay.py`), as `tests/test_overlay.py` does. No test calls `run`.
- **No fixed sleeps** anywhere (`tests/test_no_fixed_sleeps.py`). A server restarted on the same port is bound at once; if
  Windows refuses that port for a moment, the test asks again through `waiting.until` (10 s), the one place nothing can signal.

## Step 1. The address: `app_address`

**Test first** (`tests/test_overlay_app.py`, fails because the module does not exist):

- `app_address(text) -> tuple[str, int]` takes `192.168.1.20` → `("192.168.1.20", 8770)`, `192.168.1.20:8770`,
  `http://192.168.1.20:8770/`, `127.0.0.1:9000` → `("127.0.0.1", 9000)`, `localhost` and `LOCALHOST:8770` →
  `("127.0.0.1", 8770)`.
- It raises `ValueError` with the right line for each of: `pc.local:8770`, `''`, `192.168.1` (not a number address);
  `8.8.8.8`, `127.0.0.2` (not this computer or a home address); `[::1]:8770`, `fe80::1` (IPv6); `https://192.168.1.20:8770`
  (HTTPS); `192.168.1.20:0`, `192.168.1.20:70000`, `192.168.1.20:80a`, `192.168.1.20:` (port);
  `http://192.168.1.20:8770/#/settings` (anything after the address).

**Change** (`leafpeek/tools/overlay_sources.py`, new): `app_address` in this order:

1. Strip spaces. A text starting with `https://` (any case): HTTPS line. Remove a leading `http://` (any case), then one
   trailing `/`.
2. Anything left with `/`, `#`, `?` or `@`: the "only an address" line. A `[` or more than one `:`: IPv6 line.
3. Split at the last `:`. A port must be ASCII digits from 1 to `ports.HIGHEST`; otherwise the port line. No port: 8770.
4. The name `localhost` (any case) becomes `127.0.0.1`. Taken: `127.0.0.1`, or what `quiet_server.home_address` takes.
   Any other IPv4 address: the "not a home address" line. Anything else: the name line.

The lines, each starting `leafpeek overlay cannot start: --app <text as typed>`:

- name: `is not a number address. Give the address browser-app printed, such as http://192.168.1.20:8770 (it refuses names).`
- not home: `is not this computer (127.0.0.1) or an address on a home network (10.x.x.x, 172.16.x.x to 172.31.x.x, 192.168.x.x or 169.254.x.x).`
- IPv6: `is an IPv6 address. Give the IPv4 address browser-app printed, such as 192.168.1.20:8770.`
- HTTPS: `uses https://, which LeafPeek's page does not serve yet. Give the http:// address browser-app printed.`
- port: `has no usable port: a port is a number from 1 to 65535; browser-app prints its own, 8770 unless --port changed it.`
- only an address: `holds more than an address. Give only the address and port browser-app printed, such as http://192.168.1.20:8770.`

`ports.out_of_range` is not used: its line tells the reader to start with `--port`, which `leafpeek overlay` does not take.

**Done when:** the new tests pass.

## Step 2. `Connected` through a `Source`; `Lines` for standard input

**Test first:** `Connected` given a stand-in `Source` (a class in the test whose `run(handed)` hands two views and returns)
draws the second view's plugin card, and a button press reaches the stand-in's `send`. Fails: `Connected` takes no source.

**Change:**

- `overlay_sources.Source`, a base class with: `run(handed: Callable[[dict], None]) -> None` (blocks, hands each new view,
  returns when the views end or `close` is called); `send(message) -> None`; `notices() -> list[tuple[str, str]]` (the
  source's own, as `(text, tone)`); `drawable(view) -> dict` (the view as drawn now; `Lines` returns it unchanged);
  `targets() -> Targets`; `close() -> None`; and `ended: bool`.
- `Lines(views: Iterable[str], out: TextIO)`: today's `Connected.read` and `Connected._send`, moved. `targets()` is
  `RemoteTargets()`; `notices()` is empty.
- `Connected(views, out=None, platform=None, *, opener=None, clock=time.monotonic)`: a `Source` is used as given; anything
  else is wrapped in `Lines(views, out)`, so the three callers (`tests/test_settings_window_tools.py:157`,
  `tests/test_host.py:255`, `tests/test_logs.py:468`) and `_run` keep working unchanged. `Screen` gets the source's
  `targets()`, `opener` and `clock`. `_draw` is `self._screen.shapes(source.drawable(view), notices=source.notices())`.
  `start()` starts the source's thread; `close()` calls `source.close()` and joins the thread (6-second limit, a safety net
  that logs a warning). `run()` is `start()`, `overlay.run(until=…)`, then `close()` in `finally`. A `handed` hook
  (attribute, default does nothing) is called after each new view is kept.
- `leafpeek/host/screen.py`: `report(text: str, tone: str = "warning") -> None` puts `(text, tone)` on `_reports`, shown
  for `REPORT_KEPT` (10 s), from any thread.

**Done when:** the new test and `tests/test_settings_window_tools.py`, `tests/test_host.py`, `tests/test_logs.py`,
`tests/test_overlay.py` pass.

## Step 3. `AppSource`: views and messages over `browser-app`'s HTTP (D2, D3)

**Test first** (criterion 2, through a real `web_page` server and the fake host):

- The first view is handed and drawn (its plugin's card on the canvas). A view the test changes is handed within 1 s
  (wait on `handed`). The same text again hands nothing: a counter on `handed` stays the same over the next three
  questions (the fake wait's record shows three more 0.1 s waits). The spec's "the fake canvas counts drawings" is checked
  this way, since `Overlay` draws every 0.1 s whatever the view.
- Pressing a plugin's card button puts `{"type": "click", …}` on the fake host's queue. A small recording server checks the
  headers: `Host: 127.0.0.1:<port>`, `Origin: http://127.0.0.1:<port>`, `Content-Type: application/json`.
- A refused message (the fake host raises `ValueError("No such setting.")`): `overlay.log` has the sentence, the next
  drawing shows it as a notice, and views keep being drawn.
- A `/send` that never answers: a small server whose `do_GET` answers `/view` with the test's view and whose `do_POST`
  blocks on an Event. After a button press, a view the test changes is still handed within 1 s; the test then sets the
  Event so the blocked connection ends.
- A message of a type outside `click`, `page`, `turn`, `setting`, `text_size` is not posted and is logged.

**Change** (`overlay_sources.AppSource(address: tuple[str, int], *, wait=None, clock=time.monotonic, answer_within=5.0)`):

- **Views.** A loop on its own thread: `GET /view` on a fresh `http.client.HTTPConnection(host, port,
  timeout=answer_within)`, with `Host: <host>:<port>` written by the source, always with the port. On 200, when the body
  differs from the last body handed, `json.loads` and hand it. Then `wait(host.INTERVAL)` (0.1 s); stop when it returns
  True (closing).
- **Messages.** `send` checks the type against `MESSAGES` and puts the message on a `queue.SimpleQueue`; a second thread
  posts each in order to `/send` with `Host` as above and `Origin: http://<host>:<port>`, body `json.dumps(message)`.
  204 is done; 400 logs the body (the host's sentence) as a warning and calls the `report` hook `Connected` sets to
  `Screen.report`; any other answer or error is logged once per kind.
- **Closing.** `close()` sets the closing event, puts a stop marker on the queue, and closes both threads' current
  connections, which cuts off a question under way.
- `targets()` returns `AppTargets` once step 5 exists; until then `RemoteTargets()`.

**Done when:** the new tests pass.

## Step 4. Lost and found again (D5)

**Test first** (criteria 3, 4 and 5):

- Lost: after `server.shutdown()` and `server.server_close()`, the next drawing has no card and no plugin shape, and has the
  notice `Reconnecting to LeafPeek at 127.0.0.1:<port>: nothing answers on that port. Is leafpeek browser-app running?`.
  The fake wait's record after the loss is 1, 2, 4, 5, 5. A server started again on the same port with the same fake host
  brings the card and shapes back with no new `Connected`, and the next failure starts again at 1.
- A setting changed while lost (the text size, in the settings window) is not posted: the fake host's queue stays empty and the log says it
  was dropped. After the server is back and its view is handed, with Screen's fake clock moved past `SENT_KEPT`, the
  settings window shows the fake host's value.
- 403 (small server): one question, then no more (the fake wait's record has no retry wait); the 403 notice.
- 200 with `hello`, and 200 with `{"scale": 1}` (no `plugins`): the "not as LeafPeek's page does" reason.
- A server that accepts and closes without answering: the "closed the connection without answering" reason.
- Before the first view (the source not started): the drawing has the dock's Settings button and the info notice
  `Connecting to LeafPeek at 127.0.0.1:<port>`.
- With `AppSource`, a view whose `reading.state` is `no_picture` draws the plugin's card and none of its shapes; the same
  view through `Lines` draws its shapes (as today).

**Change** (`overlay_sources.py` and `AppSource`):

- **States**: `connecting`, `reading`, `lost` (with a reason), `refused`. A failure moves to `lost` and waits
  `BACKOFF = (1, 2, 4, 5)`, the last repeated; a 200 view moves to `reading` and resets it. 403 moves to `refused` and the
  loop ends.
- **A view** is a JSON object whose `scale` is a number and whose `plugins` is a list; anything else is "not a view".
- **`drawable(view)`**: before any view, `EMPTY_VIEW` (every key `Host.view` gives, with `scale` 1, `picture` None, no
  plugins, `reading.state` `no_picture`). In `lost` or `refused`, the last view with each plugin's `panel` emptied and
  `shapes` emptied, so the dock alone stays. In `reading` with `reading.state` other than `reading`, the view with each
  plugin's `shapes` emptied. Otherwise the view as it came. Copies only; the kept view is not changed.
- **`notices()`**: `connecting` gives `(Connecting to LeafPeek at <a>, info)`; `lost` gives `(Reconnecting to LeafPeek at
  <a>: <reason>, warning)`; `refused` gives `(LeafPeek at <a> refused this overlay (403). Give --app the number address
  browser-app printed. It is not asked again until the overlay is started again., warning)`. `<a>` is `host:port`.
- **Reasons**, chosen as `browser_share._reason` chooses (through `__cause__` too), worded for `browser-app`:
  - `ConnectionRefusedError`: `nothing answers on that port. Is leafpeek browser-app running?`, and for an address other
    than 127.0.0.1 `… running there, with --network?`
  - other `ConnectionError` (reset, aborted, `http.client.RemoteDisconnected`): `it closed the connection without
    answering: it was stopped, or it does not let this computer in (start browser-app with --network, and this computer's
    address after it when browser-app's --share names another computer).`
  - `TimeoutError`: `no answer in 5 seconds. The address may be wrong, or that computer's firewall keeps the connection out
    (on Windows the network must be Private and Python allowed; docs/displays.md).`
  - `OSError` with `EHOSTUNREACH` or `ENETUNREACH`: `this computer finds no way to that address. It may be wrong or on
    another network; on a Mac, allow Local Network for the terminal (docs/displays.md).`
  - another status, or not a view: `it answered, but not as LeafPeek's page does.`; any other error: its own text.
- **Telling**: each new notice text is printed to standard error and logged once (warning); on the first view after a
  loss, `LeafPeek at <a> answers again.` is printed and logged (info).
- **Messages while not `reading`** are dropped and logged at info, both when `send` is called and when the sending thread
  finds the state changed.

**Done when:** the new tests pass, with the step 3 tests.

## Step 5. `AppTargets` (D7)

**Test first** (`tests/test_targets.py`, criterion 6): `AppTargets(("192.168.1.20", 8770)).where("configure", "core")` is
`Target("web", "http://192.168.1.20:8770/#/settings/core")`; for the plugin `Market Analyzer/x` the owner is
percent-encoded as `encodeURIComponent` does (`Market%20Analyzer%2Fx`); `logs` gives `logs.where(owner)[1]` and
`screenshots` `CAPTURES_ELSEWHERE`, as `RemoteTargets`; `local` is False, so the last button reads Close overlay. Through
`Connected` with `AppSource` and a fake opener, pressing Configure opens that address.

**Change:** `leafpeek/host/targets.py` gains `AppTargets(RemoteTargets)` overriding only `configure`, with
`urllib.parse.quote(owner, safe="!'()*-._~")` (the characters `encodeURIComponent` leaves). Its module docstring's
"The paired overlay will add a third" becomes a line naming `AppTargets`. `AppSource.targets()` returns it.

**Done when:** the new tests pass.

## Step 6. The `--app` option (D1)

**Test first** (criterion 1, end to end): `cli.main(["overlay", "--app", text])` for each refused text of step 1 returns 1,
prints exactly one line to standard error, constructs no `Connected` (a stand-in records constructions), and opens no
connection (a stand-in for `socket.create_connection` and `http.client.HTTPConnection.connect` records calls; none). The
spec's "a server that counts connections sees 0" is checked this way, since most refused texts name no server a test could
run. For `192.168.1.20` the stand-in `Connected` is given an `AppSource` for `("192.168.1.20", 8770)`, and its `run` is
called. Without `--app`, `Connected(sys.stdin, sys.stdout)` as today.

**Change** (`leafpeek/tools/overlay.py`): `COMMAND`'s parser adds `--app ADDRESS` with help `the address
browser-app printed on another computer, such as http://192.168.1.20:8770; without it, views come on standard input`.
`_run` calls `app_address` first and returns 1 on `ValueError`, before anything else is made. The command's one-line
description becomes `Show on top of the game what LeafPeek elsewhere reads: from browser-app with --app, otherwise on
standard input`.

**Done when:** the new tests pass and `leafpeek overlay --help` names `--app`.

## Step 7. The development line (D8)

**Test first** (criterion 7): `Trips(clock)` given trips of 10, 20, 30 … 100 ms and 25 views handed over a fake minute
gives `overlay: request trip median 55 ms, 90th percentile 91 ms; 0.4 views drawn a second` (the 90th percentile by
linear interpolation, as `statistics.quantiles(method="inclusive")` gives it); nothing before the minute; the counts start
again after each line. With `LEAFPEEK_DEVELOPMENT=1`, `AppSource` prints that line to standard error and logs it; with it
unset, or `0`, nothing is printed.

**Change:** `Trips` in `overlay_sources.py`; `AppSource` times each `/view` question from send to the end of the body
(`clock`), counts views handed, and asks `Trips.line(now)` after each question. Development mode is read once at start,
as `run._development` reads it: only `1` turns it on.

**Done when:** the new tests pass.

## Step 8. Drawings in the right place: part A (needs part A merged)

1. Merge `main` into this branch once part A is merged there. Where both touched `leafpeek/tools/overlay.py`, keep part
   A's placement and its notices, and add the source's notices to the same `notices=` list in `Connected._draw`.
2. Check D6's four points against the merged code, and write in the implement round which code holds each. If one is
   missing, stop and say so: this item does not add a mapping of its own.

**Test first** (written once part A's code is there, asserting only outcomes, not part A's names): for a view with
part A's share kind of a window and a fake game window whose frame differs from its drawing area, `Connected` with
`AppSource` draws the same plugin shapes as `Connected` with `Lines` given the same view. For a view with a whole-screen
share, it draws part A's notice and no plugin shapes, and, while lost, both part A's notice rules and the Reconnecting
notice hold. Fails before the merge, since the view's share kind is ignored.

**Done when:** these tests and every test touched by the merge pass.

## Step 9. Documentation Sync

Every entry whose trigger fires, in one block (the documentation-sync skill):

- **`docs/displays.md` [Public-Display-API].** "The overlay for a host somewhere else": a part on `--app`: the address
  it takes, what is drawn before the first view and while lost (the table of D5, in sentences), that a message made while
  lost is dropped, Configure opening `browser-app`'s settings page in this computer's browser, Open logs as for any core
  elsewhere, the development line, and that the Development plugin is not there. "From another computer on the home
  network": the third command, `leafpeek overlay --app http://192.168.1.20:8770` on Windows; that the overlay is let in as
  the share's computer is; that an overlay on a third computer needs its address after `--network`; and for the reverse
  setup (game on the Mac), the Mac's Local Network permission for the overlay's terminal.
- **`docs/design.md` [Design-Decision].** Section 2, after the home-network paragraph: `leafpeek overlay --app` reaches
  only the address the user typed, which must be this computer or a home-network address, over plain HTTP; it receives
  only views and sends only display messages. Section 12.8, the paragraph on a host elsewhere: `--app` and the `Source`
  split, and that part C adds a WebSocket source. A dated review-history line for the decisions of review round 1.
- **`docs/compatibility.md` [Compatibility].** Under "A browser's screen sharing", "Learning items, the overlay and
  plugins": the row "The overlay on the game's computer, LeafPeek on another (`--app`)", Untested until step 10, with its
  evidence links (this item, the capability, `tests/test_overlay_app.py`). Step 10 sets its marks, the delay, and whether
  a window share lines up on Windows.
- **`README.md` [Public-CLI-API].** "The others": `overlay --app` draws on the game what `browser-app` on another computer
  reads, with a link to docs/displays.md.
- **`docs/release-notes/upcoming/2026-12-21-at-home-the.md` [User-Visible].** For players: the overlay can now run on the
  game's computer while LeafPeek runs on another computer at home; the command; what it shows when the connection is lost.
- **Capability records** (the capabilities-create skill), as `capabilities.yaml` lists:
  - new `tools/browser-share/home-network/overlay`, with the spec's sentence, Subject `overlay`, `frame-streaming`,
    `web-app`, Status `Partial` and Gaps: no password; IPv4 number addresses only; plain HTTP; the Development plugin's
    buttons absent; drawings that follow the pointer trail it by the delay; and, until step 10, "not yet tried on the PC".
  - `tools/browser-share/home-network`: the description names the overlay as the third program.
  - `apps/overlay`: the Gap's first sentence becomes "With a host on another computer, the developer brings the
    connection, except `browser-app` on the home network (`leafpeek overlay --app`)."
- **Not fired:** `examples/`, `examples/web_page.py`, `docs/plugins.md`, `CONTRIBUTING.md`, `AGENTS.md`,
  `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`; README's [Public-Engine-API] (no exported name changes).

**Done when:** `tcw validate` has 0 errors and 0 warnings, and `.venv/bin/leafpeek check-rules leafpeek/` exits 0.

## Step 10. Checks on the PC, and the owner's part

After step 8 and step 9. The Windows session runs the spec's Windows checks 1 to 9 and 11 with this branch on the PC (the
orchestrator says how it reaches the PC; nothing is pushed by the implementer), the game open with the owner's leave, the
Mac's commands run by the Mac session. Results go in the item's QA notes, and the compatibility row and the new capability's
Status and Gaps are set from them in the same branch.

Check 10 (the delay) and the player-shop hover need the owner playing. They are **not a collection task**: a task's
results are LeafPeek's own recordings or captures, which are of the game's window alone and never show the overlay (design
12.8), and the Development plugin that shows tasks runs only in `leafpeek run`, not in this setup. They are QA scenario 5,
run by the Windows session with the owner at the PC:

1. Start the setup of checks 1 to 3, with the Debugger and the Market Analyzer on.
2. Start a screen recording of the PC's whole screen at 60 frames a second (Xbox Game Bar or OBS), outside the repository.
3. The owner opens and closes a panel the Debugger outlines (the inventory) ten times, a second or two apart.
4. The owner opens a player shop and rests the pointer on four rows in turn, a few seconds each.
5. Stop the recording. Count frames from the panel appearing to the Debugger's box appearing, for each of the ten; and from
   the description box appearing to the Market Analyzer's mark appearing beside it, for each row where it appears.
6. Write down the median and the largest of each, in milliseconds, with the overlay's last development lines.
7. Delete the recording (it shows other players).

## Verification

What the tests cannot check, and who checks it:

- **On the PC** (step 10): drawings within 2 pixels in a window and the game's own full screen (needs part A), the whole-screen
  notice, Configure opening Chrome, the lost and recovered states with a real `browser-app`, `reading.per_second` not
  dropping with the overlay on (ten questions a second), and the name refusal on Windows.
- **By the owner** (step 10, QA scenario 5): the delay and the pointer-following trail, measured once.
- **Criterion 8**, by the implementer before review: `git diff main --stat` shows no change to `pyproject.toml`,
  `leafpeek/host/web_page.py`, `leafpeek/tools/browser_app.py` or `leafpeek/platform/`; `check-rules` exits 0; `tcw
  validate` passes; the orchestrator runs the full suite (`tools/test.py`).
- **The reverse setup** (game on the Mac) is optional and tried if time allows; its result goes in the compatibility row.

## Spec corrections made while planning

- D6: "before this item's implement starts" became "before step 8 of the plan and the merge"; steps 1 to 7 can be built first.
- "Checks on the Windows PC": the owner's part is QA scenario 5, not a collection task, for the reason in step 10.

## Self-review

- Criteria 1 → steps 1 and 6; 2 → step 3; 3, 4, 5 → step 4; 6 → step 5; 7 → step 7; 8 → Verification; the Windows
  checks → step 10; D9 → step 9; D6 → step 8. Every step traces to a criterion or a decision.
- Two tests are narrowed from the spec's wording, each saying why: "the fake canvas counts drawings" (step 3) and "a
  server that counts connections" (step 6).

## For the owner to confirm

1. The owner's checks (the delay and the player-shop hover) are one QA session with the Windows session, not a collection
   task, since LeafPeek's recordings cannot show the overlay.
2. Steps 1 to 7 are built before part A lands; the merge waits for part A (D6 relaxed accordingly).
3. `--app` takes `127.0.0.1` and `localhost` but no other loopback address, and refuses a path, `#` or `?` after the
   address; the lines' wording is as in step 1.
4. The sender refuses any message type outside the display set, as a guard, though `Screen` sends only `click` and `setting`.
