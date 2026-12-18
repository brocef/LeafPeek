# Plan: `--network` on browser-share and browser-app

Follows the spec's decisions D1 to D9, as revised after plan review round 1. Each step leaves `.venv/bin/pytest` passing.
Corrected during implement round 1 for plan review round 2's build instructions (comment 20261218T014258Z): `addresses`
became two methods, `peer` and `arrived_at` (instruction 1); both options use `action="extend"` (instruction 4); the
commands' tests use a stop stand-in that stops at once (instruction 7); browser-app's `tell` is one write (instruction 8).

"Network peer" in a test means: a server bound to 127.0.0.1 whose `peer` and `arrived_at` (step 1) are replaced, for that
one server, by `lambda client_address: "192.168.1.30"` and `lambda connection: "192.168.1.20"` (`as_peer` in
`tests/test_web_page.py`). "Listed" means the server's `peers` holds `192.168.1.30`.

## How the tests avoid the network

- **No test binds `0.0.0.0`.** On Windows, and on a Mac with its firewall on, that makes the system ask during the run.
  A test that needs a server with a list sets `quiet_server.EVERYWHERE` to `"127.0.0.1"` with `monkeypatch`, and builds
  the server with `peers=("192.168.1.30",)`. So the one function that binds (`quiet_server.bound`, step 1) must read the
  module's `EVERYWHERE` when it is called; nothing may import the name.
- **That the commands ask for `0.0.0.0`** is shown by replacing the constructor (`web_page.listen`,
  `browser_share.Share`) with a stand-in that records its arguments and raises `OSError` so nothing starts, plus one
  plain assertion that `quiet_server.EVERYWHERE == "0.0.0.0"`.
- **The address finder** is replaced by `monkeypatch.setattr(quiet_server, "network_address", lambda: "192.168.1.20")`
  (or `lambda: None`).
- **A refused peer** is checked with the existing `closed_without_answer(port, data)` (`tests/test_web_page.py:658`),
  which reads until the server closes and returns what came: `b""`. Both an orderly close and a reset count, so it holds
  on Windows too.
- **No fixed sleeps.** Every request is answered before the call returns, as in today's tests. A test that runs `_run`
  to the end stops it through a stand-in for `platform.stop_requests()` whose `handle` calls the stop function at once
  (`_StopsAtOnce`; the older `_Stops` does not), so the command's waiting loop never runs. D9's test waits on a
  `threading.Event` that its stand-in for `latest` sets on the call after its list is used up, and that call then blocks
  until the input is closed, so the reader neither spins nor is read too early; a time limit is only a failing safety net,
  and `SharedInput.retry` (step 3) is set to 0.

## Step 1. The rules, in `leafpeek/host/quiet_server.py`

Changes `leafpeek/host/quiet_server.py` and `tests/test_quiet_server.py`.

- **Names.** `EVERYWHERE = "0.0.0.0"`, `HERE = "127.0.0.1"`; `LOOPBACK = IPv4Network("127.0.0.0/8")`; `HOME`: the
  networks of spec D3 (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`) as `ipaddress.IPv4Network`
  values.
- **`home_address(text: str) -> str | None`.** The address in Python's normal form (`str(IPv4Address(text))`) when `text`
  parses as an IPv4 address inside `HOME`; None for anything else, including what does not parse.
- **`this_computer(address: str) -> bool`.** Whether `address` parses as an IPv4 address in `LOOPBACK`.
- **`network_list(given: list[str], what: str, share: str | None = None) -> tuple[str, ...]`.** The list of spec D3, in
  order: the host part of `share` (before its last colon, all of it when it has none) when `home_address` takes it, then
  each of `given`, each address once, in normal form. Raises `ValueError` whose text is one of D3's lines, starting with
  `what` ("browser-share cannot start" or "browser-app cannot start"):
  - the first entry of `given` that `home_address` refuses gives the "is not an address on a home network" line (an
    empty text is shown as `''`);
  - with nothing listed and `share` given, the "--network lets in the computer that --share names" line, with "is this
    computer" when `this_computer` takes the host, else "is not a number address on a home network".
- **`who(peers: tuple[str, ...]) -> tuple[str, str]`.** For D7's lines: the addresses joined with ", ", and "that
  computer" or "those computers".
- **`own_host(host, port, also=())` and `own_post(host, origin, port, also=())`.** `also` is a tuple of extra names
  accepted as the name part, compared lower-cased like `OWN_NAMES`. Without `also` they behave exactly as today;
  `own_post` passes `also` to `own_host`.
- **`network_address() -> str | None`.** As spec D7 says: a `SOCK_DGRAM` socket in a `with`, `connect(("192.0.2.1", 9))`,
  `getsockname()[0]`; that address if `home_address` takes it, else None; None on `OSError`. A docstring says no packet
  is sent.
- **`QuietServer`.**
  - A class attribute `peers: tuple[str, ...] = ()`.
  - `peer(self, client_address) -> str`, returning `client_address[0]`, and `arrived_at(self, connection) -> str`,
    returning `connection.getsockname()[0]`: the peer and the address the connection arrived at. Tests replace them.
  - `verify_request(self, request, client_address) -> bool`: `this_computer(peer) or peer in self.peers`, with the
    peer from `self.peer(client_address)`, and nothing else asked of the system. Any exception gives False: the standard
    library calls it outside its own error handling, where an exception would stop the server (review round 2,
    instruction 1). A comment cites spec D3: the standard library closes the connection when this returns False, before
    reading anything.
  - `names(self, handler) -> tuple[bool, tuple[str, ...]]`: `(this_computer(peer), (arrived_at,) if self.peers else ())`.
    `arrived_at` is asked only when `peers` is not empty, and an `OSError` from it gives no extra name. Every handler that
    uses the network rules calls it first.
  - The class docstring gains a fourth point: who may connect (spec D3).
- **`bound(port: int, handler, peers: tuple[str, ...] = ()) -> QuietServer`.** Binds `(EVERYWHERE if peers else HERE,
  port)`, reading the module's `EVERYWHERE` and `HERE` at the call, and sets `server.peers = peers` before returning.
  Raises `OSError` as the constructor does.

Tests (given strings, and small servers):

- `home_address` and `network_list` with spec criterion 3's tables, including the order, the share host first, a
  repeated address listed once, and the text of each `ValueError`.
- `this_computer` for `127.0.0.1`, `127.1.2.3` (True) and `192.168.1.20`, `""` (False).
- Criterion 8 for `own_host` and `own_post`, with `also=("192.168.1.20",)` and without.
- `network_address` returning None when `socket.socket` is replaced by one whose `connect` raises `OSError`, and None
  when `getsockname` gives `8.8.8.8` or `100.64.0.1`.
- `who` with one and two addresses.
- The bind (instruction 5): with `HERE` patched to `192.0.2.1`, which no computer has, and `EVERYWHERE` to `127.0.0.1`,
  `bound` with a list binds and without one raises `OSError`; criterion 1's tests do not patch `EVERYWHERE`.
- Criterion 4 on a bare `QuietServer` from `bound` (with `EVERYWHERE` patched) and a handler that answers 200 and
  counts its calls: with `192.168.1.30` listed, a network peer gets 200; with `addresses` giving `192.168.1.31`,
  `203.0.113.5` or `100.64.0.1` as the peer, GET, POST, HEAD and OPTIONS each give `closed_without_answer(...) == b""`,
  and the handler's count stays 0; with no list, a network peer is closed too (criterion 1's rule).

Done when: `tests/test_quiet_server.py` passes with its old cases unchanged.

## Step 2. The plugins' page, in `leafpeek/host/web_page.py`

Changes `leafpeek/host/web_page.py`, `tests/test_web_page.py` and `tests/test_browser_check.py` (a test only).

- **`listen(port, peers=())`** returns `quiet_server.bound(port, Handler, peers)`. `serve(host, port=8770)` stays as it is,
  so `leafpeek run` and `examples/web_page.py` are unchanged.
- **`Handler._allowed(self, post: bool) -> bool`.** Takes `(_, also)` from `self.server.names(self)`, then
  `own_host(Host, port, also)` for a GET or `own_post(Host, Origin, port, also)` for a POST. `do_GET` and `do_POST` use
  it in place of `_own` (`web_page.py:73-80`) and today's `own_post` call (`web_page.py:127`). The class docstring says
  what the page answers with and without a list.
- **`start`.** After today's line, when `server.peers` is not empty, prints spec D7's browser-app line, with
  `quiet_server.network_address()` or the "not found" wording, and `quiet_server.who(server.peers)`. Today's line is
  unchanged.

Tests:

- Criterion 1 for this server: `server_address[0] == "127.0.0.1"` and `peers == ()`; a network peer is closed with no
  answer for `GET /` and for a POST to `/send`. And for `browser_check`, in `tests/test_browser_check.py`: a network peer
  of its server is closed with no answer (no code change there; the rule is `QuietServer`'s).
- Criterion 7, with `192.168.1.30` listed: `/` and `/view` 200; `/send` 204 with the stand-in for `host.send`; the three
  refused POSTs, through the existing `refused_before_the_body`; `GET /view` with `Host: evil.example:<port>` and with
  `Host: 0.0.0.0:<port>` 403; `REFUSED_NAMES` and `MIXED` from a loopback peer and from the listed network peer, all 403.
- Criterion 4 for this server: peers `203.0.113.5` and `192.168.1.31` closed for `GET /` and `POST /send`.
- Criterion 9's browser-app line from `start`: one address and two, the finder giving `192.168.1.20` and giving None.
  `test_start_says_where_the_page_is` stays as it is.

Done when: `tests/test_web_page.py` and `tests/test_browser_check.py` pass.

## Step 3. Why reading fails, in `leafpeek/tools/browser_share.py`

Changes `leafpeek/tools/browser_share.py` and `tests/test_browser_share.py`. Independent of `--network`, so it comes
before the commands that use it.

- **`class Answered(OSError)`** with a `status` attribute. `latest` raises it for a status other than 200 and 204, with
  the same text as today ("the share answered 403"), so callers that catch `OSError` are unchanged.
- **`why(error: BaseException, address: str, seconds: float) -> str`.** Spec D9's line for `error`, after "Reading the
  share at <address>: ". It looks at `error`, and at `error.__cause__` when `error` is not one of the kinds below (so
  `http.client.RemoteDisconnected`, which `latest` wraps, is found). In this order: `Answered` (403, or another status);
  `ConnectionRefusedError`; any other `ConnectionError` (reset, aborted, `RemoteDisconnected`); `TimeoutError` (with
  `seconds`); `socket.gaierror`; an `OSError` whose `errno` is `errno.EHOSTUNREACH` or `errno.ENETUNREACH`; else the
  error's own text.
- **`SharedInput(address, clock, tell=None)`**, and a class attribute `retry = 1.0`: the seconds `_follow` waits after a
  failure, used in place of both of today's `self._closed.wait(1.0)` (`browser_share.py:196`, `:211`).
- **`_follow`** keeps the last line told (None at first). After a failed `latest`, it computes `why(error, self.address,
  WAIT + 2)`; if `tell` is set and the line differs from the last, it calls `tell(line)` and keeps it. After a `latest`
  that answers, if a line was told, it calls `tell("Reading the share at <address>: it answers again.")` and forgets the
  line. `tell` is called inside a `try`, so an error in it never ends the thread.

Tests:

- Criterion 10's sequence, with `browser_share.latest` replaced by a stand-in that raises or answers from a list, sets an
  event when the list is used up, and then answers `None` until closed; `retry` set to 0; `tell` appends to a list.
- Each row of D9's table from `why`, with the errors criterion 10 names; `RemoteDisconnected` is produced by a real
  `latest` against a bare socket server that accepts and closes, so the wrapping is tested as it happens.
- Without `tell`, the same sequence runs and nothing is printed (`capfd` empty).

Done when: `tests/test_browser_share.py` passes.

## Step 4. `browser-app --network`, in `leafpeek/tools/browser_app.py`

Changes `leafpeek/tools/browser_app.py` and `tests/test_browser_share.py`.

- **`_arguments`**: `--network`, `nargs="*"`, `action="extend"`, `default=None`, `metavar="ADDRESS"`, help "also let these
  computers on the home network open the plugins' page, with no password; the computer --share names is let in without
  being named (docs/displays.md)".
- **`host_for(data_folder, leafpeek_folder, share, tell=None)`** passes `tell` to `SharedInput`.
- **`_run`**: after the port range check, when `args.network is not None`, `peers = quiet_server.network_list(
  args.network, "browser-app cannot start", share=args.share)`; a `ValueError` prints its text on standard error and
  returns 1. Else `peers = ()`. Then `web_page.listen(args.port, peers)`, and `host_for(..., tell)`, where the module's
  `tell(line)` writes the line and its line ending in one `sys.stdout.write`, then flushes (instruction 8).
- The two existing tests that build `argparse.Namespace(port=..., share=...)` for `browser_app._run`
  (`tests/test_browser_share.py:431`, `:448`) add `network=None`.

Tests:

- Criterion 2: parsing `--network` alone gives `[]`, its absence `None`; with `web_page.listen` replaced by a recording
  stand-in that raises `OSError`, `--share 192.168.1.10:8772 --network` passes `("192.168.1.10",)` and its absence `()`.
- Criterion 3's browser-app cases through `_run`: the refusals print one line on standard error, return 1, and the
  `listen` stand-in is never called.
- Criterion 9 through `_run`, with `Host.start` and `Host.stop` replaced (the port tests replace `Host.start`), the stop
  stand-in, `EVERYWHERE` set to `127.0.0.1` and the finder replaced.

Done when: `tests/test_browser_share.py` passes.

## Step 5. `browser-share --network`, in `leafpeek/tools/browser_share.py`

Changes `leafpeek/tools/browser_share.py` and `tests/test_browser_share.py`. This is the step whose mistake would let the
network feed or open the share, so it comes after the rules and their tests exist.

- **`Share.__init__(self, port=PORT, clock=..., peers=())`**: `self.server = quiet_server.bound(port, Handler, peers)`.
  `self.address` stays `127.0.0.1:<port>`.
- **`Handler`**: a helper as in step 2, plus spec D5: when `names` says the peer is not this computer, every path but
  `GET /latest` is 403, and so is every POST, before the body is read. `/latest` keeps its reader-header check after the
  `Host` check. The module docstring ("Everything stays on this computer", `browser_share.py:6`) and the `Share`
  docstring say what changes with `--network`.
- **`_arguments`**: `--network`, `nargs="+"`, `action="extend"`, `default=None`, `metavar="ADDRESS"`, help "also let these
  computers on the home network read the game's pictures, with no password (docs/displays.md)".
- **`_run`**: after the port range check, when `args.network is not None`, `peers = quiet_server.network_list(
  args.network, "browser-share cannot start")`, a `ValueError` printed on standard error with return 1; then
  `Share(args.port, peers=peers)`; after today's two lines, spec D7's browser-share line when `peers` is not empty.
- The existing tests that build `argparse.Namespace(port=port)` for `browser_share._run` (`tests/test_browser_share.py:398`,
  `:413`) add `network=None`.

Tests:

- Criteria 1, 5 and 6 for this server, with a listed network peer. For criterion 6, `latest(share)` from this computer
  afterwards answers 204, so nothing was taken; a loopback peer still opens the page and posts and reads as today.
- Criterion 4 for this server: peers `203.0.113.5` and `192.168.1.31` closed for `GET /latest` (with the header) and
  `POST /picture`.
- `REFUSED_NAMES` and `MIXED` for `POST /picture` on a server with a list, from a loopback peer: all 403.
- Criterion 2: `--network` with no address exits 2 through the parser; with `Share` replaced by a recording stand-in that
  raises `OSError`, `--network 192.168.1.30 192.168.1.31` passes both, and its absence `()`.
- Criterion 3's refusals through `_run`: one line on standard error, return 1, the `Share` stand-in never called.
- Criterion 9 through `_run`, with `webbrowser.open` replaced as the `started` fixture does.
- `WAIT` set to 0.1 where a test reads `/latest` with no picture, as today's tests do.

Done when: `tests/test_browser_share.py` passes.

## Step 6. Documentation Sync

One block, after the code:

- `docs/displays.md` — **[Public-Display-API]** fires ("sharing one game with several readers"). In "Sharing the game
  once, for readers that come and go" (`docs/displays.md:196-218`): change "everything stays on this computer" to say
  "unless `--network` is given". Add a part "From another computer on the home network" with all that spec criterion 11
  lists:
  - The owner's two-computer commands: `leafpeek browser-share --network <Mac address>` on Windows, then
    `leafpeek browser-app --share <Windows address>:8772 --network` on the Mac, and Chrome on Windows at
    `http://<Mac address>:8770`.
  - How to find each computer's address (spec D7), and that browser-app may be started first to print its own.
  - That only the listed computers connect (and browser-app's `--share` computer), others getting a closed connection;
    that the share page stays at http://127.0.0.1:8772/ on the game's computer; that `--share` takes the number address
    the share prints (no `.local` names); that anyone using a listed computer can read the pictures or use the plugins'
    pages with no password.
  - Windows' firewall question, the network profile (how to see and change it; "Public" stays closed), the Mac's
    firewall, and macOS's Local Network permission, as spec D8 says.
  - That browser-app says why it cannot read the share (D9's reasons in one short list), and that a reader whose address
    changed needs the share started again (or a router that keeps one address for it).
- `examples/web_page.py` — [Public-Display-API]: evaluated, no change; it calls `web_page.serve`, which keeps its
  arguments.
- `docs/compatibility.md` — **[Compatibility]** fires (a way pictures arrive changes: the readers may run on another
  computer). Under "A browser's screen sharing" (`docs/compatibility.md:171-173`), say the readers run on the same
  computer, or on another on the home network with `--network`. Add a line under "Browsers", "Readers on another computer
  on the home network (`--network`)", marked Untested, with the capability record as evidence. The owner's QA round makes
  it Supported.
- `docs/design.md` — **[Design-Decision]** fires.
  - In "Sending pictures and results elsewhere" (`docs/design.md:116-123`), after "By default everything listens only on
    the same computer (`127.0.0.1`).", add: `leafpeek browser-share --network ADDRESS ...` and `leafpeek browser-app
    --network [ADDRESS ...]` also listen on the home network for that run only, and let in only the home-network
    addresses the user typed (for `browser-app`, also the computer its `--share` names); every other computer's
    connection is closed unanswered, and the share's page and its pictures are still taken from the same computer only.
    That is how the sentence's "addresses that the user … has configured" holds (decided 2026-12-17, the home-network
    item).
  - In section 19, "Review history", a dated entry: "The home-network item, plan review round 1 (2026-12-17)": who may
    connect is a list the user types, not every private address, so that design section 2's rule on where pictures go
    holds; the check runs before a request is read.
- Capability records (the capabilities-create skill):
  - `tools/browser-share/home-network` added with `tcw capabilities add` under `tools/browser-share`; Subject
    `leafpeek.taxonomy/frame-streaming` and `leafpeek.taxonomy/web-app`; Status Partial, Gaps "Untested on a real home
    network until the owner's two-computer test. No password; only the computers named; IPv4 number addresses only; the
    share page opens only on the game's computer." The ledger has no "Untested" status, so Partial with that gap is how
    it agrees with the compatibility row; the owner's QA makes it Supported and drops that gap.
  - `tools/browser-share`'s Gaps: "This computer only" becomes the wording of spec "Capability changes", and its
    description says that browser-app says why it cannot read the share.
- `docs/release-notes/upcoming/2026-12-17-opt-in-home-network-listening-for-browser-share-and-browser-app-so-the-game-can-be-played-and-shared-on-one.md`
  — **[User-Visible]** fires: a short note for players: the two options, that only the named computers connect, with no
  password; and that browser-app now says why it cannot read the share.
- `README.md` — [Public-CLI-API] fires (an option is added): evaluated, no change; "The others" names these commands
  without options and points to `docs/displays.md`. [Public-API] and [Public-Engine-API]: do not fire.
- `docs/plugins.md`, `CONTRIBUTING.md`, `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`: do not
  fire.

Done when: `tcw validate` reports no errors (a warning that the stage does not match is expected until the item moves).

## Step 7. Checks

`.venv/bin/pytest` (whole suite), `.venv/bin/leafpeek check-rules leafpeek/` (exit 0), `tcw validate`. The orchestrator
asks the Windows session (`lp-win`) for the full suite on Windows (spec criterion 13).

## Verification the tests cannot do

- **The owner's two-computer test** (spec criterion 12, the QA plan comment): real network, real firewalls, Chrome on
  Windows opening the Mac's page, the Mac being refused the share page, and a share listing another address.
- **That binding `0.0.0.0` works with `SO_EXCLUSIVEADDRUSE` on Windows and `SO_REUSEADDR` on the Mac** is shown only by
  the owner's run, since no test binds it.
- **That a peer the list refuses sees a closed connection on a real network**, and how Chrome shows it, is shown only by
  the owner's run (the tests use 127.0.0.1 with the peer replaced).
- **The firewall dialogs, the network profile setting and macOS's Local Network permission** in `docs/displays.md` are
  written from how Windows and macOS usually behave; the owner's report corrects them if they differ. So are D9's
  reasons for a real firewall or refusal: which error each produces is an assumption until then.

## Self-review

Every spec criterion has a step: 1 (steps 1, 2, 5), 2 (steps 4, 5), 3 (steps 1, 4, 5), 4 (steps 1, 2, 5), 5 and 6
(step 5), 7 (step 2), 8 (step 1), 9 (steps 1, 2, 4, 5), 10 (step 3), 11 (step 6), 12 (Verification), 13 (step 7). No
step changes `browser_check.py` or `run.py`; step 2 adds one test to `tests/test_browser_check.py`. Names are used the
same way throughout: `peers`, `network_list`, `home_address`, `bound`, `names`, `addresses`, `who`, `why`, `tell`,
`retry`, `Answered`. No blockers: nothing this item needs is unfinished.
