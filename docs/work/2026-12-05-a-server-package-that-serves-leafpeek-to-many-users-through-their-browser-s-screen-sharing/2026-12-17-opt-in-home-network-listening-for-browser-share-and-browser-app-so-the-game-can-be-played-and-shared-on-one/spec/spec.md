# Spec: `--network` on browser-share and browser-app, for a game shared on one computer and read on another

Revised after plan review round 1 (comment 20261218T012956Z). The biggest change: who may connect is a list of addresses
the user types (D3), not every private address. Corrected during implement round 1, as plan review round 2 asked (comment
20261218T014258Z, instructions 2 and 4): D3's repeated option, and D9's lines. That narrows the request's "any device on the network": only the
computers the user names can connect, which is what `docs/design.md`'s rule on where pictures may go asks for.

## Capability changes

- **New:** `leafpeek.capabilities/tools/browser-share/home-network`. With `--network` and the other computer's address,
  that computer reads the shared pictures (`browser-app --share <address>`), and opens `browser-app`'s plugins' page.
  Status Partial until the owner's two-computer test (its Gaps say "Untested on a real home network"); Supported after.
- **Changed:** `leafpeek.capabilities/tools/browser-share`. Its gap "This computer only" becomes "this computer, or with
  `--network` the computers the user names on the home network". `browser-app` now says why it cannot read the share (D9).

No taxonomy term changes. `tools/plugins-web-page` (the page of `leafpeek run`) does not change: `run` gets no option.

## Problem

Every LeafPeek web server listens on 127.0.0.1 only: `browser_share.py:114`, `web_page.py:161` (used by `browser-app`,
`browser_app.py:41`, and by `leafpeek run`, `run.py:155`) and `browser_check.py:187`. Each also refuses a request whose
`Host` is not `127.0.0.1:<port>` or `localhost:<port>` (`quiet_server.py:14-22`), and a POST whose `Origin` is not the
page that `Host` names (`quiet_server.py:25-30`). The servers have no password, so this is on purpose.

The reading side can already reach another computer: `browser-app --share <address>` (`browser_app.py:25`) hands the
address to `SharedInput`, whose `latest` opens a plain HTTP connection to it with the `X-LeafPeek: reader` header
(`browser_share.py:148-165`). So the owner's two-computer test (game and Chrome on Windows, core and plugins on the Mac)
fails only because the share on Windows cannot be reached from the Mac, and the plugins' page on the Mac cannot be
reached from Windows.

When reading fails, nobody is told: `SharedInput._follow` drops every error and tries again a second later
(`browser_share.py:193-197`). On one computer that is harmless. Across two, the reasons multiply (a wrong address, a
firewall, Windows calling the network "Public", the share not letting this computer in), and the owner would have to
guess which.

### Why the checks matter once the network can connect

- **The `Host` check** stops DNS rebinding: a web site makes its own name point at this computer, and a page of that site
  in the player's browser then counts as the same site as LeafPeek's server and may read its answers. It works only through
  a name the attacker controls. A number address (`192.168.1.20`) is never such a name: a page can be "from" that address
  only if that address served it, which is LeafPeek itself.
- **The `Host` and `Origin` headers prove nothing about where a connection comes from.** On 127.0.0.1 only this computer
  connects, so today they only need to tell this computer's browser pages apart. Once the network can connect, any
  program on it can write any `Host` and `Origin` it likes, for example `Host: 127.0.0.1:8772` with a forged picture. It
  cannot make its connection come from 127.0.0.1: that is decided by the system, from where the connection came.

### The share page must stay on 127.0.0.1

Chrome lets a page call `getDisplayMedia` only on a secure page; `http://127.0.0.1` counts as one, a plain-HTTP network
address does not (request). And the share's page and its `POST /picture` (`browser_share.py:68-69`, `:91-112`) start and
feed the share: a computer on the network must not open the page or send pictures in place of the game.

### The design's rule on where pictures go

`docs/design.md:116-118` says pictures travel "only to addresses that the user or the hosting application has
configured". A share that gives pictures to any private address that asks would break it. A list the user types each run
keeps it (D3).

## Design

**D1. One option, `--network`, on `browser-share` and `browser-app` only, each run.** Without it nothing changes: the
same bind, the same checks, the same printout (apart from D9, which is not tied to the option, and the one case D3
names). It is not remembered between runs and has no setting or environment variable. `leafpeek run` and
`browser-check` get no option (Non-goals).

**D2. With `--network` the server listens on all of this computer's IPv4 addresses (`0.0.0.0`).** One socket answers
both 127.0.0.1, where the share page must stay, and the home network. Binding only the computer's private address would
need a second socket for 127.0.0.1, and that address can change while a share runs for hours. IPv6 stays out: binding
`0.0.0.0` listens on IPv4 only (`HTTPServer.address_family` is `AF_INET`).

**D3. Who may connect: this computer, and the addresses the user lists.**

- **Where the check runs.** In `QuietServer.verify_request`, which the standard library calls in the serving thread
  after accepting a connection and before reading any of it; when it returns False the connection is closed with no
  answer (`socketserver.py`, `_handle_request_noblock`, lines 305-326 in Python 3.14). The address a connection comes
  from (the peer) is taken from the system, never from a header.
- **The rule.** A peer in `127.0.0.0/8` (loopback: this computer) always passes. Any other peer passes only if it is on
  the server's list of network peers. The list is empty unless `--network` fills it, so without the option every
  server behaves as today: bound to 127.0.0.1, where browsers and LeafPeek's readers arrive as loopback peers.
- **The one change without the option.** A program on this computer that connects to 127.0.0.1 from a socket bound to
  the computer's network address arrives with that address as its peer, which is not loopback: it was served before and
  is now closed. No browser and no LeafPeek reader connects that way (implement round 2).
- **What it covers.** Every method, HEAD and OPTIONS included (today they get the standard library's 501 page before any
  LeafPeek code runs), and every `QuietServer`, `browser_check`'s and `run`'s page included. A peer not on the list gets
  a closed connection, not a 403.
- **`browser-share --network ADDRESS [ADDRESS ...]`.** At least one address is required: the computers that will read
  the share. The list is those addresses.
- **`browser-app --network [ADDRESS ...]`.** The list is the host that `--share` names (the part before its last colon,
  or all of it when it has none), when that host is itself an address D3 accepts, plus every address given. The
  acceptance test then needs no address typed on the Mac: the Windows PC that runs the share is also the one that opens
  the plugins' page. If `--share` names a host that is not such an address (a name such as `pc.local`, the default
  `127.0.0.1`, or a public address) and no address is given, the command refuses to start and says why (below); with
  addresses given, the host is simply not added.
- **What an address must be.** An IPv4 number address, read by Python's `ipaddress.IPv4Address` (so `192.168.1` and
  `192.168.01.5` are not addresses), inside `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, or link-local
  `169.254.0.0/16` (two computers joined by one cable). Anything else given, `127.0.0.1` and `100.64.0.0/10` (used by
  internet providers and Tailscale) included, makes the command refuse to start.
- **Refusing to start.** One line on standard error, exit code 1, before anything is bound or started, with no
  traceback, as `ports.out_of_range` does today. For example:
  - "browser-share cannot start: --network 8.8.8.8 is not an address on a home network. Give the number address of
    each computer to let in, such as 192.168.1.30 (10.x.x.x, 172.16.x.x to 172.31.x.x, 192.168.x.x or 169.254.x.x)."
  - "browser-app cannot start: --network lets in the computer that --share names, but pc.local is not a number address
    on a home network. Give --share the number address that browser-share printed, or name the computers to let in:
    --network 192.168.1.10." For the default share the middle says "but 127.0.0.1 is this computer", and for any other
    loopback address or `localhost` likewise.
- **Why a list.** It keeps design.md's rule as written; it keeps out every other device on the network, and the peers of
  a work VPN (which may hand out `10.x` addresses) or of Docker, Parallels or VMware networks (`172.x`, `192.168.x`),
  all of which `0.0.0.0` also listens on. The cost: one address typed on the share's computer, and a restart of the share
  if the router gives the reader another address (Risks).
- **Both forms of the option.** `--network 192.168.1.30 192.168.1.31` is one option with its addresses after it, and
  `argparse`'s `nargs="+"` itself refuses `browser-share --network` with no address. Neither command has a positional
  argument, so the list cannot swallow one, and the next option (`--port`) ends it. With `action="extend"` a repeated
  option (`--network A --network B`) adds to the same list rather than silently keeping only the last address (plan review
  round 2, instruction 4). So: `nargs="+"` with `action="extend"` on browser-share, and `nargs="*"` with `action="extend"`
  and default `None` on browser-app (`--network` alone gives `[]`, its absence `None`).

**D4. Which `Host` is accepted: unchanged from the first version of this spec.** A request is the server's own when its
`Host` is `<name>:<port>` with the server's own port, and the name is `127.0.0.1` or `localhost` (as today), or, only
when the server has network peers, exactly the address of this computer that this connection arrived at (the socket's
own address, for example `192.168.1.20`). A POST's `Origin` must be `http://` followed by that same `Host`, through the
same one function as today (`own_post`).

- This needs no list of the computer's addresses, so it cannot be wrong about them: the system says which address each
  connection used. A connection to `0.0.0.0` arrives at `127.0.0.1`, so `Host: 0.0.0.0:<port>` is refused.
- Every name is still refused: `.local` names, names from a router's DNS, and any other number address. A reader is given
  the number address, which both commands print (D7).
- **Why the list does not make the `Host` check unnecessary.** The list says which computer may connect, not which page
  in that computer's browser is asking. The Windows PC on browser-app's list has a browser; a site it visits can rebind
  its name to the Mac's address, and that browser's connection would come from a listed peer. Only the `Host` check stops
  it. The same holds for the Mac's browser and `/latest`: after a rebinding the attacker's page counts as the same site
  and could send the reader header. So `/latest` keeps the `Host` check as well as its header.
- **Why the list does not simplify it either.** Taking the `Host` from the list (for example "the share host") would be
  wrong: the `Host` names the server, not the peer.

**D5. browser-share: a listed network peer may only `GET /latest`.** A request whose peer is not loopback may only
`GET /latest`, with the reader header and a `Host` that D4 accepts. The page `/`, `/look.css`, every other path and
every POST are answered 403 (the peer is listed, so it gets an answer). The rule is by peer, not by `Host`, for the
reason in the Problem. The share computer opening its own network address in its browser is refused the page as well
(its peer is not loopback, and its own address is not normally on the list), which the printout's "open
http://127.0.0.1:8772/" already avoids.

**D6. browser-app: a listed network peer gets the whole page.** With a `Host` (and for a POST an `Origin`) that D4
accepts, it gets everything this computer gets: the app, `/view`, `/send` (clicks and settings), the look, and the
plugins' own pages. The app already asks for these by path (`/view`, `/send`, `/look.json`;
`web/library/src/connection/polling.ts:58-59`), and uses no browser feature that needs a secure page, so it works from a
plain-HTTP network address.

**D7. What the commands print with `--network`.** After their usual lines, one more, naming the list. With one address:

- `browser-share --network 192.168.1.30`: "Also on the home network, with no password, for 192.168.1.30 only: any
  program on that computer can read the game's pictures. There, run: leafpeek browser-app --share 192.168.1.20:8772
  --network. The share page still opens only at http://127.0.0.1:8772/ on this computer."
- `browser-app --share 192.168.1.10:8772 --network`: "Also on the home network, with no password, at
  http://192.168.1.20:8770 for 192.168.1.10 only: anyone using that computer can open the plugins' pages and use them,
  including turning plugins on or off and changing settings."

With several addresses, they are joined with ", " and "that computer" becomes "those computers". The list is printed in
the order given, the share host first for browser-app, each address once.

When no address is found (below), browser-share says "There, run: leafpeek browser-app --share ADDRESS:8772 --network,
with this computer's network address (not found: see docs/displays.md) as ADDRESS.", and browser-app says "at this
computer's network address (not found: see docs/displays.md) on port 8770,".

`192.168.1.20` above is this computer's private IPv4 address, found as well as can be done without asking anything
outside the computer: a UDP socket "connected" to a reserved documentation address (`192.0.2.1`) gets the address the
system would send from; no packet is sent. It is printed only if D3 would accept it as an address. When none is found,
"this computer's network address (not found: see docs/displays.md)" is printed in its place. The address is used only
for printing; D3 and D4 do not depend on it.

**Finding the other computer's address first.** The share's list needs the reader's address before the share starts.
`docs/displays.md` says where to find it: on a Mac, System Settings, Wi-Fi (or Network), Details beside the connected
network, TCP/IP, "IP address", or `ipconfig getifaddr en0` in Terminal for Wi-Fi on most Macs; on Windows, Settings,
Network & internet, the connection's properties, "IPv4 address", or `ipconfig`. Alternatively, `browser-app --network`
can be started first on the reader's computer: it prints that computer's address, and says it cannot read the share
yet (D9) until the share starts.

**D8. Firewalls, the network's profile, and macOS's Local Network permission.** `docs/displays.md` says each, and how to
undo a refusal:

- On Windows, the first run with `--network` makes Windows Defender Firewall ask whether Python may communicate on
  private networks; the answer is "Allow" with private networks ticked. A network Windows calls "Public" stays closed:
  the profile is seen and changed in Settings, Network & internet, the Wi-Fi or Ethernet connection's properties,
  "Network profile type", which should be "Private network" at home. A refusal is undone under "Allow an app through
  Windows Firewall".
- On a Mac with its firewall on, macOS asks whether Python may accept incoming connections (System Settings, Network,
  Firewall).
- On a Mac, connecting to another computer on the local network may need the Local Network permission for the app the
  command runs in (Terminal or another), under System Settings, Privacy & Security, Local Network. Whether macOS asks it
  of a Python started from a terminal on this macOS version is an assumption until the owner's test.

What the dialogs show is an assumption until the owner's test (criterion 13).

**D9. browser-app says why it cannot read the share.** `SharedInput` takes an optional `tell` function (default `None`:
silent, as today, for `browser-check --shared` and programs of one's own). `browser-app` passes one that prints the line.
The first time reading fails, it tells the reason; it tells again only when the reason changes, and once, "Reading the
share at <address>: it answers again.", when reading works after a failure was told. The reasons, each after "Reading the
share at <address>: ":

| What happened | Line |
|---|---|
| The share answered 403 | "it refused this reader (403). Give --share the number address that browser-share printed, not a name." |
| It answered another status | "it answered <status>." |
| Connection refused | "nothing answers on that port. Is leafpeek browser-share running there, with --network naming this computer?"; when the share's host is this computer (a loopback address or `localhost`), "nothing answers on that port. Is leafpeek browser-share running?" |
| Closed or reset with no answer | "the share closed the connection without answering: it was stopped, or it does not let this computer in (start it with --network and this computer's address)."; when the share's host is this computer, "the share closed the connection without answering: it was stopped." |
| No answer in time | "no answer in <seconds> seconds. The address may be wrong, or that computer's firewall keeps the connection out (on Windows the network must be Private and Python allowed; docs/displays.md)." The seconds are whole ("4 seconds"). |
| No route (host or network unreachable) | "this computer finds no way to that address. It may be wrong or on another network; on a Mac, allow Local Network for the terminal (docs/displays.md)." |
| A name not found | "the name could not be found. Give the number address that browser-share printed." |
| Anything else | "<the error's own text>." |

This is not tied to `--network`: `browser-app` started before `browser-share` on one computer now says "nothing answers
on that port" once, which is a change players see (release note). A share that is stopped cuts off the question waiting
for a picture, so stopping and starting it again usually shows three lines in turn: "closed …", "nothing answers …" while
it is down, then "it answers again" (or "closed …" again, if the new share does not let this computer in). The "closed"
line names both causes because a reader cannot tell them apart (plan review round 2, instruction 2). Whether macOS's Local Network refusal shows as "no
route" is an assumption until the owner's test.

## Goals

1. The owner's two-computer test passes (request, Acceptance).
2. Without `--network`, both commands behave exactly as today, apart from D9's lines and D3's one change.
3. With `--network`, only the computers listed can connect; none of them can open the share page, send it a picture, or
   read the pictures without the reader header; and no web site can reach either server through a browser, on this
   computer or a listed one.
4. When reading the share fails, `browser-app` says why.

## Non-goals

- `leafpeek run --network`, `browser-check --network`, and any other change to `browser-check`.
- IPv6, `.local` and other names in the list or as an accepted `Host`, HTTPS, a password or sign-in (the parent item's
  web service has those).
- Opening the share page from another computer, or sharing the screen from a network address.
- Ports on the router, or anything outside the home network.
- The Mac's port overlap (Risks); it goes on the item
  `2026-12-16-on-the-mac-a-program-listening-on-all-addresses-of-a-port-does-not-stop-leafpeek-s-page-from-binding-127-0-0`
  (comment added there).
- Limits on how many connections a listed peer may open; they belong to the parent item's server.

## Acceptance criteria

Tests use no real network: binding `0.0.0.0` would make a firewall ask during the run, and a test machine may have no
network. A "network peer" below is a test connection on 127.0.0.1 for which the server is told the peer is
`192.168.1.30` and the connection arrived at `192.168.1.20`; "listed" means the server's list holds `192.168.1.30`.

1. **Off by default.** Without `--network`, each server is bound to `127.0.0.1` (its `server_address`) with an empty
   list, and a network peer's connection is closed with no answer by browser-share, browser-app's page and
   browser-check, whatever it sends. Every existing test passes unchanged, except for `network=None` added to the
   commands' argument stand-ins.
2. **Options and bind.** `browser-share --network` with no address is refused by `argparse` (exit code 2);
   `browser-share --network 192.168.1.30 192.168.1.31` gives both; `browser-app --network` alone gives `[]` and its
   absence `None`. With `--network`, both commands ask for `0.0.0.0` and the given port (a test checks the address
   requested; no test binds `0.0.0.0`).
3. **Which addresses are taken.** Given as list entries: `10.1.2.3`, `172.16.0.1`, `172.31.255.255`, `192.168.0.1`,
   `169.254.1.1` are taken; `127.0.0.1`, `0.0.0.0`, `172.32.0.1`, `100.64.0.1`, `8.8.8.8`, `203.0.113.5`, `192.168.1`,
   `192.168.01.5`, `pc.local`, `::1` and `""` are refused, each with one line naming it. Through `_run`, a refused address
   prints that line on standard error, returns 1, and binds nothing (the constructor stand-in is never called).
   browser-app: `--share 192.168.1.10:8772 --network` lists `192.168.1.10`; adding `192.168.1.11` lists both, the share
   host first; `--share pc.local:8772 --network` and the default share with `--network` refuse to start with D3's lines;
   `--share pc.local:8772 --network 192.168.1.11` lists only `192.168.1.11`.
4. **The peer check.** With `192.168.1.30` listed: a network peer passes; peers `192.168.1.31`, `203.0.113.5` and
   `100.64.0.1` get the connection closed with no answer for GET, POST, HEAD and OPTIONS, by both servers; a loopback
   peer always passes. The check is `QuietServer.verify_request`, and the handlers never run for a refused peer.
5. **Share, from the network.** With a listed network peer: `GET /latest` with the reader header and
   `Host: 192.168.1.20:<port>` gets the latest picture (200, its `X-Number`); without the header, 403; with
   `Host: 192.168.1.99:<port>`, `Host: evil.example:<port>` or `Host: 0.0.0.0:<port>`, 403.
6. **Share page and POST stay with this computer.** With a listed network peer: 403 for `GET /`, `GET /look.css`, and
   `POST /picture` with `Host: 127.0.0.1:<port>` and `Origin: http://127.0.0.1:<port>` and with
   `Host: 192.168.1.20:<port>` and `Origin: http://192.168.1.20:<port>`; no picture is taken. A loopback peer still
   opens the page and posts pictures as today.
7. **Plugins' page from the network.** With a listed network peer and `Host: 192.168.1.20:<port>`: `GET /` (200),
   `GET /view` (200), and `POST /send` with `Origin: http://192.168.1.20:<port>` is taken (204, a stand-in for
   `host.send` receives it). Refused (403): that POST with `Origin: http://127.0.0.1:<port>`, no `Origin`, or the
   rebinding pair `Host: evil.example:<port>` with `Origin: http://evil.example:<port>`; `GET /view` with
   `Host: evil.example:<port>` or `Host: 0.0.0.0:<port>`. The existing `REFUSED_NAMES` and `MIXED` tables
   (`tests/test_web_page.py:166-170`) are run again on a server with a list, from a loopback peer on both servers and from
   a listed network peer on browser-app, and every case is still refused.
8. **The `Host` rule with given strings.** `own_host` and `own_post` accept `192.168.1.20:<port>` only when given
   `192.168.1.20` as the arrived-at address, and refuse it (and `192.168.1.20` without the port, or another port) when
   not; every case in `tests/test_quiet_server.py` today still holds.
9. **Printout.** With `--network`, a list and the address finder giving `192.168.1.20`, each command prints D7's line
   with its list and `192.168.1.20`, each with "no password"; with two addresses, "those computers"; with the finder
   giving nothing, the "not found" wording. Without `--network` neither prints any of it.
10. **Why reading fails.** With a stand-in for `latest` that raises, in turn, `ConnectionRefusedError` twice, then
    `TimeoutError`, then answers, then raises `ConnectionRefusedError`: `tell` receives exactly the refused line, the
    timeout line, "it answers again", and the refused line. Each row of D9's table is produced from its error (`Answered`
    with 403 and with 500; `http.client.RemoteDisconnected` raised inside `latest` and wrapped by it;
    `ConnectionResetError`; `OSError` with `errno.EHOSTUNREACH`; `socket.gaierror`; `ValueError("odd")`). Without
    `tell`, nothing is printed.
11. **Documents.** `docs/displays.md` has a "From another computer on the home network" part: both commands, the owner's
    two-computer example, how to find each computer's address, that only the listed computers connect, that the share
    page stays at 127.0.0.1, that `--share` takes the number address, the no-password warning, the firewall prompts, the
    Windows network profile and how to change it, macOS's Local Network permission, and that a reader whose address
    changes needs the share started again. `docs/compatibility.md`'s browser section says the readers may run on
    another computer with `--network`, in a row marked Untested until the owner's test and Supported (linking the QA
    round) after. `docs/design.md`'s "Sending pictures and results elsewhere" says how `--network` keeps "only to
    addresses that the user … has configured", and its review history has a dated line for this review. The capability
    records (Partial, matching Untested) and a release note say it.
12. **The owner's test** (QA): the request's Acceptance, plus: the Mac opening `http://<Windows address>:8772/` is
    refused, a share listing another address is not read and browser-app says why, and what each firewall asked.
13. The full suite passes on the Mac and on Windows; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` has no
    errors.

## Risks

- **Anyone using a listed computer reads the game, or uses the plugins' page.** That is the option's purpose; the
  printout names the list each run. Not remembering the option (D1) keeps it from being left on.
- **An address is not proof of which device it is.** On the same network, another device can take a listed address:
  the router may give it to another device after the reader leaves, or someone can set it by hand. On a home network for
  one run this is accepted; the printout says "no password".
- **The reader's address can change** when the router hands out addresses again. The share then closes the reader's
  connections, `browser-app` says so (D9), and the share is started again with the new address. `docs/displays.md` says
  this, and that a router can keep one address for a computer.
- **The Mac's port overlap** (confirmed on the owner's Mac by the reviewer). `QuietServer` sets `SO_REUSEADDR` on the
  Mac, and with it a bind on `0.0.0.0:P` succeeds while another socket listens on `127.0.0.1:P`. So
  `browser-app --network` on 8770 starts while `leafpeek run` holds `127.0.0.1:8770`, prints its address, and the Mac's
  own browser at `http://127.0.0.1:8770` reaches `run`, while the network reaches `browser-app`. LeafPeek alone can now
  cause it. The fix goes on the 2026-12-16 item named in Non-goals. Windows refuses the bind (`platform.bind_alone`).
- **The printed address can be wrong** (a VPN taking the default route). It is only for printing; D3 and D4 do not use
  it, and the documentation says where to look the address up.
- **Chrome's rules for local networks** may change what a page at a private address may do. Today they limit public pages
  reaching private addresses, not a typed private address; criterion 12 checks it in Chrome on Windows.
- **Bandwidth.** The page sends at most about one picture a second (`browser_share.html:112`), a few megabytes each:
  well within a home network.
- **Connection limits.** A listed peer can open many connections, and each `/latest` holds its thread up to 2 seconds.
  Acceptable for a home test; a note for the parent item's server.

## Open questions for the owner

None that block. The owner sees at QA what each firewall and macOS asked (criterion 12), and whether the printed
addresses and D9's reasons were right.
