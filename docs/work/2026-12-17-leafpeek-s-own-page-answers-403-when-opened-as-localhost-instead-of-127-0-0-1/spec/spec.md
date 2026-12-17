# Spec: LeafPeek's pages open as localhost as well as 127.0.0.1

## Capability changes

- **Changed:** `leafpeek.capabilities/tools/plugins-web-page`. The page opens at http://localhost:8770 as well as
  http://127.0.0.1:8770; any other name for this computer is still refused.

No taxonomy term changes. `browser-check`'s and `browser-share`'s records name no address, so they do not change.

## Problem

LeafPeek's three web servers answer only a request whose `Host` header is exactly `127.0.0.1:<port>`:

- the page's server, `leafpeek/host/web_page.py`: `_own` (`:73-74`), used by `do_GET` (`:80`) and `do_POST` (`:127`);
- `browser-check`'s, `leafpeek/tools/browser_check.py`: `_own` (`:142-143`) against `check.address`
  (`127.0.0.1:<port>`, `:188`), used at `:146` and `:157`;
- `browser-share`'s, `leafpeek/tools/browser_share.py`: `_own` (`:61-62`) against `share.address` (`:116`), used at `:66`
  and `:92`.

Each `do_POST` also asks that `Origin` be exactly `http://127.0.0.1:<port>`. A player who types http://localhost:8770, the
name most guides use, gets 403 and an empty page (the request), though it is the same server on the same computer.

### Why the check is there

The check stops other web sites from reaching these servers through the player's browser by **DNS rebinding**: a site
whose name the attacker makes point at 127.0.0.1 can load a page from it, and the browser then sends requests to
LeafPeek's port with `Host: <attacker's name>:<port>`. Refusing every `Host` but LeafPeek's own refuses those. Every server
binds only to 127.0.0.1 (`web_page.py:161`, `browser_check.py:187`, `browser_share.py:114`), so only this computer can
connect at all; the `Host` check is about which pages in this computer's browser may.

`localhost` is as safe as `127.0.0.1` for this: it is a name for this computer by standard (RFC 6761). Chrome and Edge
never ask DNS for it, and the system's resolver answers it from its own table, so no web site can make it point anywhere
else.

### What browsers send

Checked on Windows 2026-12-17, with headless Chrome 159.0.8154.60 and Edge 159.0.4402.55 (fresh profiles), against a
server bound to 127.0.0.1 that logged each request, whose page posts to `/send` with `fetch` as LeafPeek's app does. The
system resolves `localhost` to `::1` and `127.0.0.1`.

| Typed | Page loads | `Host` (page and POST) | `Origin` (POST) |
|---|---|---|---|
| `http://localhost:P/` (Chrome, Edge) | yes | `localhost:P` | `http://localhost:P` |
| `http://127.0.0.1:P/` (Chrome, Edge) | yes | `127.0.0.1:P` | `http://127.0.0.1:P` |
| `http://[::1]:P/` (Chrome, Edge) | no: nothing listens on `::1` | (no request) | (no request) |
| `http://LocalHost:P/` (Chrome) | yes | `localhost:P` (made lower case) | `http://localhost:P` |
| `http://localhost.:P/` (Chrome) | yes | `localhost.:P` | `http://localhost.:P` |
| `http://app.localhost:P/` (Chrome) | yes | `app.localhost:P` | `http://app.localhost:P` |

With `localhost`, Chrome and Edge try `::1` first, nothing answers there, and they connect to 127.0.0.1.

**A program's reader is slower.** Timed on Windows 2026-12-17 against `Share(port=0)`: `socket.getaddrinfo("localhost")`
gives `::1` first, then `127.0.0.1`. A plain connect to `localhost:P` took 2.04 s, and to `127.0.0.1:P` 0.000 s: Windows
waits about 2 s on `::1`, where nothing listens, before it tries 127.0.0.1. `browser_share.latest` opens a connection
for each picture, so a reader given `localhost:P` would wait those 2 s before each one. The page's request is
a GET with no `Origin`; the POST from the page carries the page's own origin.

**Not checked here:** Safari (not on Windows) and Firefox (not installed). Safari on a Mac resolves `localhost` the same
way (both addresses, from the system's own table) and sends `Host` and `Origin` as above, by the same standards; the
reviewer checks it on the Mac (criterion 7).

## Decisions

**D1. Two names: `127.0.0.1` and `localhost`, in any case.** A request is the server's own when its `Host` is
`<name>:<port>`, where the name, compared lower-cased, is `127.0.0.1` or `localhost`, and the port is exactly the server's
own. Names in DNS do not depend on case, and browsers send lower case anyway (the table); refusing `LOCALHOST` would only
make a reader's "nothing answers" message misleading (decided at plan review).

- **Every other name is still refused**, including `localhost` without the port, `localhost.`, `app.localhost`, another
  port, and any other name that points at this computer. `localhost.` and `*.localhost` reach the server in Chrome, but no
  guide uses them, and a resolver outside the browser may ask DNS for them, so they are left out.
- **`[::1]` is not added.** The servers bind only to 127.0.0.1, so no request for `[::1]` reaches them (the table).
  Listening on `::1` too is a change of what LeafPeek listens on, not of this check, and is not asked for.

**D2. A POST's `Host` and `Origin` are checked together, by one function.** A POST is taken only when its `Host` passes
D1 and its `Origin` is `http://` followed by that same `Host` (the name compared lower-cased; `http://` and the port
exact). One function takes the `Host`, the `Origin` and the server's port and checks both, so that no server can use the
`Origin` rule alone: on its own, "`Origin` matches `Host`" is true of a rebinding pair (`Host: evil.example:8770`,
`Origin: http://evil.example:8770`), which today's fixed `Origin` string refuses (plan review, finding 1).

So a page opened as localhost posts as localhost, and one opened as 127.0.0.1 as 127.0.0.1, which is what the browsers
send (the table). A POST that mixes the two names (possible only from one of LeafPeek's own pages naming the other
address, which none does: they all use paths such as `/send`) is refused. A missing `Origin` is still refused.

**D3. All three servers change.** `browser-check` and `browser-share` have the same check for the same reason, and a
person may open their pages as localhost too. A program's reader of the share (`--share` of `browser-app` and
`browser-check`, `SharedInput`) keeps `127.0.0.1:8772` as its default and is not advised to use `localhost`: on Windows
each read would first wait about 2 s on `::1` (Problem, "A program's reader is slower"). The share would answer such a
reader, but this item makes no claim for it.

**D4. One rule in one place.** `leafpeek/host/quiet_server.py`, which all three servers already use, gains the two names
and two functions: `own_host(host, port)` for every request, and `own_post(host, origin, port)` for a POST, which calls
`own_host` itself. Each server's `_own` and `do_POST` use them. What each server prints and opens stays `127.0.0.1`
(`The plugins are at http://127.0.0.1:8770`, the share's and the check's pages).

## Goals

1. http://localhost:<port> opens and uses each of the three pages: the page, its views and the app's files, `/send` from
   the app, the check's and the share's posts of pictures and their `/done`.
2. Every other `Host`, and every POST whose `Origin` is not the page its own accepted `Host` names, is refused as today.

## Non-goals

- Listening on `::1`, or on any address but 127.0.0.1.
- Changing what LeafPeek prints or opens, or the readers' default share address.
- `*.localhost` and `localhost.`.

## Acceptance criteria

1. For each of the three servers, a GET of `/` with `Host: localhost:<port>`, and with `Host: LocalHost:<port>`, answers
   200, as with `127.0.0.1:<port>`.
2. The page's `/send` takes a message with `Host: localhost:<port>` and `Origin: http://localhost:<port>` (204, and a
   stand-in for `host.send` receives it), and the check's and the share's `/picture` take a picture so (as with
   `127.0.0.1`).
3. Each of the three servers refuses (403):
   - a GET with a `Host` of `localhost` (no port), `localhost.:<port>`, `app.localhost:<port>`, `[::1]:<port>`,
     `localhost:<another port>` or `elsewhere.example:<port>`;
   - a POST with each of those as `Host` and `http://` followed by the same text as `Origin` (the rebinding pair);
   - a POST with `Host: localhost:<port>` and `Origin: http://127.0.0.1:<port>`, the other way round, or no `Origin`.
   Refused POSTs send no body (the refused-origin item). The existing refusal tests pass unchanged.
4. Tests of `own_host` and `own_post` with given strings show D1 and D2, the rebinding pair included.
5. `docs/displays.md` says the pages open as localhost too, and that every other name is refused; the capability record
   `tools/plugins-web-page` says so; a release note says it.
6. The full suite passes on Windows and on the Mac; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports no
   errors.
7. **On the Mac, by the reviewer or the owner:** Safari opens http://localhost:8770 while `leafpeek run` runs, and a
   button on a plugin's page works (the `/send` from Safari is taken).

## Risks

- **A program listening on `[::1]:<port>`.** It does not conflict with LeafPeek's bind on 127.0.0.1, and browsers try
  `::1` first, so http://localhost:8770 would open that program instead of LeafPeek, while http://127.0.0.1:8770 still
  opens LeafPeek. LeafPeek's port check sees only 127.0.0.1. The item on the Mac's all-addresses port (filed by the
  orchestrator) covers the same kind of overlap; this item does not change it.
- **A reader given `localhost`** waits about 2 s on Windows before each read (D3). It is not the default, and no document
  suggests it.
- **A browser that sends `Host` with a trailing dot.** Chrome keeps a typed trailing dot; such a page is refused, as today.
- **A system whose `localhost` does not mean this computer** (an edited hosts file). The servers still bind only to
  127.0.0.1, so a request reaches them only from this computer; a page of another site still cannot name `localhost`
  unless the person who controls the computer made it so.
- **Safari is unchecked on Windows** (criterion 7 covers it on the Mac).
