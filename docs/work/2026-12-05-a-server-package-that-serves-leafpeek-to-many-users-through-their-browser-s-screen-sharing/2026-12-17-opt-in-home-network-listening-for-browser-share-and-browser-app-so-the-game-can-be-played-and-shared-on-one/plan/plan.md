# Plan: `--network` on browser-share and browser-app

Follows the spec's decisions D1 to D8. Each step leaves `.venv/bin/pytest` passing. "Network peer" in a test means: a
server bound to 127.0.0.1 whose `addresses` (step 1) is replaced, for that one server, by
`lambda connection, client: ("192.168.1.30", "192.168.1.20")`.

## How the tests avoid the network

- No test binds `0.0.0.0`: on Windows and on a Mac with its firewall on, that makes the system ask during the run. A test
  that needs a server with the network rules sets `quiet_server.EVERYWHERE` to `"127.0.0.1"` with `monkeypatch` and
  builds the server with `network=True`. So the code that binds must read `quiet_server.EVERYWHERE` when it binds (as
  `quiet_server.EVERYWHERE`), never import the name.
- A test that the commands ask for `0.0.0.0` replaces the constructor (`web_page.listen`, `browser_share.Share`) with a
  stand-in that records its arguments, and checks one plain assertion that `quiet_server.EVERYWHERE == "0.0.0.0"`.
- The address finder is replaced in tests by `monkeypatch.setattr(quiet_server, "network_address", lambda: "192.168.1.20")`
  (or `lambda: None`).
- No fixed sleeps: every request is answered before the call returns, as in today's tests. A test that runs `_run` stops
  it through a stand-in for `platform.stop_requests()` whose `handle` calls the stop function at once, so the command's
  waiting loop never runs.

## Step 1. The rules, in `leafpeek/host/quiet_server.py`

Changes `leafpeek/host/quiet_server.py` and `tests/test_quiet_server.py`.

- `EVERYWHERE = "0.0.0.0"` and `HERE = "127.0.0.1"`.
- `PRIVATE`: the networks of spec D3 as `ipaddress.IPv4Network` values (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`,
  `192.168.0.0/16`, `169.254.0.0/16`).
- `private_peer(address: str) -> bool`: whether `address` parses as an IPv4 address inside `PRIVATE`; False for anything
  that does not parse.
- `this_computer(address: str) -> bool`: whether `address` parses as an IPv4 address in `127.0.0.0/8`.
- `own_host(host, port, also=())` and `own_post(host, origin, port, also=())`: `also` is a tuple of extra names accepted
  as the name part, compared lower-cased like `OWN_NAMES`. Without `also` they behave exactly as today; `own_post` passes
  `also` to `own_host`.
- `network_address() -> str | None`: this computer's address as spec D7 says (a `SOCK_DGRAM` socket, `connect(("192.0.2.1",
  9))`, `getsockname()[0]`, closed in a `with`); the address if `private_peer` takes it and it is not in `127.0.0.0/8`,
  else None; None on `OSError`. A docstring says no packet is sent.
- `QuietServer`: a class attribute `network = False`; a method `addresses(self, connection, client_address) ->
  tuple[str, str]` returning `(client_address[0], connection.getsockname()[0])`; and a method
  `names(self, handler) -> tuple[bool, tuple[str, ...]] | None` that every handler calls first: it takes the two addresses
  through `self.addresses(handler.connection, handler.client_address)` and returns None when `network` is on and the peer
  fails `private_peer`, else `(this_computer(peer), (arrived_at,) if self.network else ())`. (With `network` off the
  server is bound to 127.0.0.1, so every peer is this computer; the method still returns `also=()` then.)

Tests (pure, given strings): spec criterion 6's peer table for `private_peer`; criterion 7 for `own_host` and `own_post`
with `also=("192.168.1.20",)` and without; `this_computer` for `127.0.0.1`, `127.1.2.3` (True) and `192.168.1.20`, `""`
(False); `network_address` returning None when `socket.socket` is replaced by one whose `connect` raises `OSError`, and
None when `getsockname` gives `8.8.8.8`; a server with `network = True` and replaced `addresses` giving
`("203.0.113.5", "192.168.1.20")` returns None from `names`.

Done when: `tests/test_quiet_server.py` passes with its old cases unchanged.

## Step 2. The plugins' page, in `leafpeek/host/web_page.py`

Changes `leafpeek/host/web_page.py` and `tests/test_web_page.py`.

- `listen(port, network=False)`: binds `(quiet_server.EVERYWHERE if network else quiet_server.HERE, port)`, then sets
  `server.network = network`. `serve(host, port=8770)` stays as it is (always off).
- `Handler`: one helper `_allowed(self, post: bool) -> bool` that calls `self.server.names(self)`; None means 403; else
  `own_host(Host, port, also)` for a GET, `own_post(Host, Origin, port, also)` for a POST. `do_GET` and `do_POST` use it
  in place of `_own` and today's `own_post` call. The class docstring says what the page answers with and without
  `--network`.
- `start`: after today's line, when `server.network` is on, prints spec D7's browser-app line, with
  `quiet_server.network_address()` or the "not found" wording. Today's line is unchanged.

Tests: criterion 1 for this server (off: `server_address[0] == "127.0.0.1"`; a network peer with
`Host: 192.168.1.20:<port>` gets 403 for `/`); criterion 5 (a network peer with the network rules: `/` and `/view` 200,
`/send` 204 with the stand-in for `host.send`, and the three refused POSTs, using the existing `refused_before_the_body`);
criterion 6 for `/` and `/send` with peer `203.0.113.5` and `100.64.0.1`; criterion 8's browser-app line from `start`
with the finder giving `192.168.1.20` and giving None. `test_start_says_where_the_page_is` stays as it is.

Done when: `tests/test_web_page.py` passes.

## Step 3. `browser-app --network`, in `leafpeek/tools/browser_app.py`

Changes `leafpeek/tools/browser_app.py` and `tests/test_browser_share.py`.

- `_arguments`: `--network`, `action="store_true"`, help "also answer other computers on the home network, with no
  password (docs/displays.md)".
- `_run`: `web_page.listen(args.port, args.network)`.
- The two existing tests that build `argparse.Namespace(port=..., share=...)` for `browser_app._run` add `network=False`.

Tests: criterion 2 (with `web_page.listen` replaced by a stand-in that records `(port, network)` and raises `OSError` so
nothing starts: `--network` passes `True`, its absence `False`); criterion 8 through `_run` with `Host.start` and `Host.stop` replaced
(the port tests replace `Host.start`), the stop stand-in of "How the tests avoid the network", `EVERYWHERE` set to `127.0.0.1`, and the finder
replaced.

Done when: `tests/test_browser_share.py` passes.

## Step 4. `browser-share --network`, in `leafpeek/tools/browser_share.py`

Changes `leafpeek/tools/browser_share.py` and `tests/test_browser_share.py`. This is the step whose mistake would let the
network feed or open the share, so it comes after the rules and their tests exist.

- `Share.__init__(self, port=PORT, clock=..., network=False)`: binds `(quiet_server.EVERYWHERE if network else
  quiet_server.HERE, port)` and sets `self.server.network = network`. `self.address` stays `127.0.0.1:<port>`.
- `Handler`: a helper as in step 2, plus spec D5: when `names` says the peer is not this computer, every path but
  `GET /latest` is 403, and so is every POST, before the body is read. `/latest` keeps its reader-header check after the
  `Host` check. The module docstring and the `Share` docstring say what changes with `--network`.
- `_arguments`: `--network`, same help as step 3 but "read the game's pictures". `_run`: `Share(args.port,
  network=args.network)`; after today's two lines, spec D7's browser-share line when on.
- The existing tests that build `argparse.Namespace(port=port)` for `browser_share._run` add `network=False`.

Tests: criteria 1, 3, 4 and 6 for this server (a network peer with the network rules; for criterion 4, `latest(share)`
from this computer afterwards answers 204, so nothing was taken; and a loopback peer still posts and reads as today);
criterion 2 with `Share` replaced by a recording stand-in that raises `OSError`; criterion 8 through `_run` with
`webbrowser.open` replaced as the `started` fixture does. With `WAIT` set to 0.1 where a test reads `/latest` with no
picture, as today's tests do.

Done when: `tests/test_browser_share.py` passes.

## Step 5. Documentation Sync

One block, after the code:

- `docs/displays.md` — **[Public-Display-API]** fires ("sharing one game with several readers"). In "Sharing the game once,
  for readers that come and go" (`docs/displays.md:196-218`): change "everything stays on this computer" to say "unless
  `--network` is given", and add a part "From another computer on the home network" with what spec criterion 9 lists:
  the owner's two-computer commands, that the share page stays at http://127.0.0.1:8772/ on the game's computer, that
  `--share` takes the number address the share prints (no `.local` names), that anyone on the network can read the
  pictures or use the plugins' pages with no password, Windows' firewall question (allow on private networks; a network
  set to "Public" stays closed; a refusal is undone under "Allow an app through Windows Firewall"), and the Mac's
  (System Settings, Network, Firewall).
- `examples/web_page.py` — [Public-Display-API]: evaluated, no change; it calls `web_page.serve`, which keeps its
  arguments.
- `docs/compatibility.md` — **[Compatibility]** fires (a way pictures arrive changes: the readers may run on another
  computer). Under "A browser's screen sharing" (`docs/compatibility.md:171-173`), say the readers run on the same
  computer, or on another on the home network with `--network`; add a row under "Other picture sources" or a line under
  "Browsers" for "Readers on another computer on the home network (`--network`)" marked Untested, with evidence the
  capability record; the owner's QA round makes it Supported.
- `docs/design.md` — **[Design-Decision]** fires: in "Sending pictures and results elsewhere" (`docs/design.md:116-123`),
  after "By default everything listens only on the same computer (`127.0.0.1`).", add that `browser-share --network` and
  `browser-app --network` also listen on the home network, refusing addresses outside private networks, with the share
  page and its pictures still taken from this computer only (decided 2026-12-17, this item).
- Capability records — `tools/browser-share/home-network` added with `tcw capabilities add` under `tools/browser-share`
  (as the capabilities-create skill says; Subject `leafpeek.taxonomy/frame-streaming` and `leafpeek.taxonomy/web-app`;
  Status Supported; Gaps: "No password; IPv4 number addresses only; the share page opens only on the game's computer;
  tried on one home network."), and `tools/browser-share`'s Gaps changed from "This computer only" as spec "Capability
  changes" says.
- `docs/release-notes/upcoming/2026-12-17-opt-in-home-network-listening-for-browser-share-and-browser-app-so-the-game-can-be-played-and-shared-on-one.md`
  — **[User-Visible]** fires: a short note for players.
- `README.md` — [Public-CLI-API] fires (an option is added): evaluated, no change; "The others" names these commands
  without options and points to `docs/displays.md`. [Public-API] and [Public-Engine-API]: do not fire.
- `docs/plugins.md`, `CONTRIBUTING.md`, `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`: do not
  fire.

Done when: `tcw validate` reports no errors (a warning that the stage does not match is expected until the item moves).

## Step 6. Checks

`.venv/bin/pytest` (whole suite), `.venv/bin/leafpeek check-rules leafpeek/` (exit 0), `tcw validate`. The orchestrator
asks the Windows session (`lp-win`) for the full suite on Windows (spec criterion 11).

## Verification the tests cannot do

- **The owner's two-computer test** (spec criterion 10, the QA plan comment): real network, real firewalls, Chrome on
  Windows opening the Mac's page, and the Mac being refused the share page.
- **That binding `0.0.0.0` works with `SO_EXCLUSIVEADDRUSE` on Windows and `SO_REUSEADDR` on the Mac** is shown only by
  the owner's run, since no test binds it.
- **The firewall dialogs' wording** in `docs/displays.md` is written from how Windows and macOS usually behave; the owner's
  report corrects it if it differs.

## Self-review

Every spec criterion has a step: 1 (steps 2 and 4), 2 (steps 3 and 4), 3 and 4 (step 4), 5 (step 2), 6 (steps 1, 2, 4),
7 (step 1), 8 (steps 2 to 4), 9 (step 5), 10 (Verification), 11 (step 6). No step changes `browser_check.py` or
`run.py`. No blockers: nothing this item needs is unfinished.
