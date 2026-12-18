# Spec: `--network` on browser-share and browser-app, for a game shared on one computer and read on another

## Capability changes

- **New:** `leafpeek.capabilities/tools/browser-share/home-network`. With `--network`, another computer on the home network
  reads the shared pictures (`browser-app --share <address>`), and opens `browser-app`'s plugins' page.
- **Changed:** `leafpeek.capabilities/tools/browser-share`. Its gap "This computer only" becomes "this computer, or the
  home network with `--network`".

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

## Decisions

**D1. One option, `--network`, on `browser-share` and `browser-app` only, each run.** Without it nothing changes: the
same bind, the same checks, the same printout. It is not remembered between runs and has no setting or environment
variable. `leafpeek run` and `browser-check` get no option (Non-goals).

**D2. With `--network` the server listens on all of this computer's IPv4 addresses (`0.0.0.0`).** One socket answers
both 127.0.0.1, where the share page must stay, and the home network. Binding only the computer's private address would
need a second socket for 127.0.0.1, and that address can change while a share runs for hours. IPv6 stays out: binding
`0.0.0.0` listens on IPv4 only.

**D3. Who may connect: this computer and private networks only.** The address a connection comes from (the peer) must be
loopback (`127.0.0.0/8`) or in a private range: `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, or link-local
`169.254.0.0/16` (two computers joined by one cable). Anything else is answered 403. This refuses the internet if the
computer has a public address (a laptop on some networks), not other devices on a café's private Wi-Fi: the printout's
warning (D7) and, on Windows, the firewall's "Public network" setting are what cover those. `100.64.0.0/10` (shared by
internet providers, and used by Tailscale) is not included.

**D4. Which `Host` is accepted: the server's own names, and with `--network` the address the connection arrived at.**
A request is the server's own when its `Host` is `<name>:<port>` with the server's own port, and the name is `127.0.0.1`
or `localhost` (as today), or, with `--network` only, exactly the address of this computer that this connection arrived
at (the socket's own address, for example `192.168.1.20`). A POST's `Origin` must be `http://` followed by that same
`Host`, through the same one function as today (`own_post`).

- This needs no list of the computer's addresses, so it cannot be wrong about them: the system says which address each
  connection used.
- Every name is still refused: `.local` names, names from a router's DNS, and any other number address. A reader is given
  the number address, which both commands print (D7).
- `/latest` keeps the `Host` check as well as its reader header: after a rebinding, the attacker's page counts as the
  same site, and could send the header.

**D5. browser-share: from the network, only `GET /latest`.** A request whose peer is not loopback may only `GET /latest`,
with the reader header and a `Host` that D4 accepts. The page `/`, `/look.css`, every other path and every POST are
answered 403 to it. The rule is by peer, not by `Host`, for the reason in the Problem. The share computer opening its own
network address in its browser is a network peer too and is refused the page, which the printout's "open
http://127.0.0.1:8772/" already avoids.

**D6. browser-app: from the network, the whole page.** A peer allowed by D3, with a `Host` (and for a POST an `Origin`)
that D4 accepts, gets everything this computer gets: the app, `/view`, `/send` (clicks and settings), the look, and the
plugins' own pages. The app already asks for these by path (`/view`, `/send`, `/look.json`; `web/library/src/connection/polling.ts:58-59`),
and uses no browser feature that needs a secure page, so it works from a plain-HTTP network address.

**D7. What the commands print with `--network`.** After their usual lines:

- `browser-share`: "Also on the home network, with no password: any device on it can read the game's pictures. Readers on
  another computer: leafpeek browser-app --share 192.168.1.20:8772. The share page still opens only at
  http://127.0.0.1:8772/ on this computer."
- `browser-app`: "Also on the home network, with no password, at http://192.168.1.20:8770: any device on it can open the
  plugins' pages and use them, including turning plugins on or off and changing settings."

The address printed is this computer's private IPv4 address, found as well as can be done without asking anything
outside the computer: a UDP socket "connected" to a reserved documentation address (`192.0.2.1`) gets the address the
system would send from; no packet is sent. It is printed only if it is in a D3 private range. When none is found, the line
says "this computer's network address (not found: see the system's network settings)" in its place. The address is used
only for printing; D4 does not depend on it.

**D8. Firewalls.** On Windows, the first run with `--network` makes Windows Defender Firewall ask whether Python may
communicate on private networks; the answer is "Allow" with private networks ticked, and a network Windows calls "Public"
stays closed. On a Mac with its firewall on, macOS asks whether Python may accept incoming connections. `docs/displays.md`
says both, and how to undo a refusal. (What the dialogs show is an assumption until the owner's test; criterion 10.)

## Goals

1. The owner's two-computer test passes (request, Acceptance).
2. Without `--network`, both commands behave exactly as today.
3. With `--network`, no computer on the network can open the share page, send it a picture, or read the pictures without
   the reader header; and no other web site can reach either server through a browser, on this computer or another.

## Non-goals

- `leafpeek run --network`, `browser-check --network`, and any change to `browser-check`.
- IPv6, `.local` and other names, HTTPS, a password or sign-in (the parent item's web service has those).
- Opening the share page from another computer, or sharing the screen from a network address.
- Ports on the router, or anything outside the home network.
- The Mac's port overlap (item `2026-12-16-on-the-mac-a-program-listening-on-all-addresses-of-a-port-does-not-stop-leafpeek-s-page-from-binding-127-0-0`):
  see Risks.

## Acceptance criteria

Tests use no real network: binding `0.0.0.0` would make a firewall ask during the run, and a test machine may have no
network. A "network peer" below is a test connection on 127.0.0.1 for which
the server is told the peer is `192.168.1.30` and the connection arrived at `192.168.1.20`.

1. **Off by default.** Without `--network`, each server is bound to `127.0.0.1` (its `server_address`), and a network
   peer with `Host: 192.168.1.20:<port>` is refused (403) by both servers for `GET /` and, on the share, `GET /latest`
   with the reader header. Every existing test passes unchanged except for the added `network=False` in the commands'
   argument stand-ins.
2. **Bind.** With `--network`, both commands ask for `0.0.0.0` and the given port (a test checks the address requested;
   no test binds `0.0.0.0`).
3. **Share, from the network.** With `--network`: a network peer's `GET /latest` with the reader header and
   `Host: 192.168.1.20:<port>` gets the latest picture (200, its `X-Number`); without the header, 403; with
   `Host: 192.168.1.99:<port>` or `Host: evil.example:<port>`, 403.
4. **Share page and POST stay with this computer.** With `--network`, a network peer is answered 403 for `GET /`,
   `GET /look.css`, and `POST /picture` with `Host: 127.0.0.1:<port>` and `Origin: http://127.0.0.1:<port>` and with
   `Host: 192.168.1.20:<port>` and `Origin: http://192.168.1.20:<port>`; no picture is taken. A loopback peer still opens
   the page and posts pictures as today.
5. **Plugins' page from the network.** With `--network`, a network peer with `Host: 192.168.1.20:<port>` gets `GET /`
   (200) and `GET /view` (200), and `POST /send` with `Origin: http://192.168.1.20:<port>` is taken (204, a stand-in
   for `host.send` receives it). That POST with `Origin: http://127.0.0.1:<port>`, no `Origin`, or the rebinding pair
   `Host: evil.example:<port>` with `Origin: http://evil.example:<port>`, is refused (403).
6. **Peers outside private networks.** With `--network`, a peer of `203.0.113.5` or `100.64.0.1` is refused (403) by
   both servers for every request that a `192.168.1.30` peer gets. Tests of the peer rule with given strings accept
   `127.0.0.1`, `10.1.2.3`, `172.16.0.1`, `172.31.255.255`, `192.168.0.1`, `169.254.1.1`, and refuse `172.32.0.1`,
   `100.64.0.1`, `8.8.8.8`, `203.0.113.5`, `""` and `"not an address"`.
7. **The `Host` rule with given strings.** `own_host` and `own_post` accept `192.168.1.20:<port>` only when given
   `192.168.1.20` as the arrived-at address, and refuse it (and `192.168.1.20` without the port, or another port) when
   not; every case in `tests/test_quiet_server.py` today still holds.
8. **Printout.** With `--network` and the address finder giving `192.168.1.20`, `browser-share` prints the D7 lines with
   `--share 192.168.1.20:<port>` and `browser-app` prints `http://192.168.1.20:<port>`, each with "no password"; with the
   finder giving nothing, the "not found" wording. Without `--network` neither prints any of it.
9. **Documents.** `docs/displays.md` has a "From another computer on the home network" part: both commands, the owner's
   two-computer example, that the share page stays at 127.0.0.1, that `--share` takes the number address, the
   no-password warning, and both firewall prompts. `docs/compatibility.md`'s browser section says the readers may run on
   another computer with `--network`, marked Untested until the owner's test and Supported (linking the QA round) after.
   `docs/design.md`'s "By default everything listens only on the same computer" names the option. The capability records
   and a release note say it.
10. **The owner's test** (QA): the request's Acceptance, plus: the Mac opening `http://<Windows address>:8772/` is refused,
    and what each firewall asked.
11. The full suite passes on the Mac and on Windows; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` has no errors.

## Risks

- **Anyone on the same network reads the game, or uses the plugins' page.** That is the option's purpose; the printout says
  it each run. On a shared network (café, dormitory) it is real. Not remembering the option (D1) keeps it from being left on.
- **The Mac's port overlap.** On a Mac, `SO_REUSEADDR` lets a bind on `0.0.0.0:8770` succeed while `leafpeek run` holds
  `127.0.0.1:8770`; this computer's browser then reaches `run`, and the network reaches `browser-app`. The existing item
  on the Mac's all-addresses port covers this kind of overlap; this item does not change it. Windows refuses the bind
  (`platform.bind_alone`).
- **The printed address can be wrong** (a VPN taking the default route). It is only a hint; D4 does not use it, and the
  documentation says where to look the address up.
- **Chrome's rules for local networks** may change what a page at a private address may do. Today they limit public pages
  reaching private addresses, not a typed private address; criterion 10 checks it in Chrome on Windows.
- **Bandwidth.** The page sends at most about one picture a second (`browser_share.html:112`), a few megabytes each:
  well within a home network.

## Open questions for the owner

None that block. The owner sees at QA what each firewall asked (criterion 10), and whether the printed address was right.
