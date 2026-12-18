# Request

Asked by the owner on 2026-12-17.

## What and why

The owner wants a two-computer test today: the game and Chrome run on the Windows PC, and the core and plugins run on the
Mac, with both computers on the same home network. Nothing on the router changes.

Most of it exists. `leafpeek browser-share` on Windows serves the shared pictures, and `leafpeek browser-app --share
<address>` on the Mac already reads them from any address. What stops it is that every LeafPeek web server (`QuietServer`)
listens on 127.0.0.1 only, and refuses a Host header other than `127.0.0.1:<port>` or `localhost:<port>`. That is on
purpose: these servers have no password.

So: an option the user has to turn on (for example `--network`) on `browser-share` and on `browser-app`, which makes that
server listen on the home network as well and accept requests addressed to this computer's network address. Without the
option nothing changes.

`browser-app` gets it too, so the owner can watch the plugins' pages from the Windows PC.

This is a step toward the web service (the parent item), not the web service itself: there the browser sends pictures to
the server over HTTPS, with sign-in.

## Product changes

- Added: `leafpeek browser-share --network` and `leafpeek browser-app --network` let another computer on the home network
  read the shared pictures, or open the plugins' pages.

## Constraints

- Off unless asked for, each run. The command says plainly, when it starts, that any device on the network can now read the
  game's pictures (or use the plugins' pages), and at which address.
- The share page that calls `getDisplayMedia` is still opened at 127.0.0.1 on the computer running the game: Chrome allows
  screen sharing only on a secure page, and a plain-HTTP network address is not one. The share page itself must still
  refuse to be opened from another computer if that would let it be used to start or take over a share.
- POSTs from a browser keep the Host-and-Origin check (`own_post`): a page from the network address is accepted only with
  the matching Origin. The DNS-rebinding protection stays for every name that is not this computer's own address.
- `/latest` keeps requiring its reader header.
- Windows asks once whether Python may use private networks; the documentation says so.
- `docs/compatibility.md` and `docs/displays.md` change in the same change (CLAUDE.md).
- No fixed sleeps in tests.

## Acceptance

The owner's two-computer test: Windows runs `browser-share --network`, the owner shares the game window, the Mac runs
`LEAFPEEK_DEVELOPMENT=1 leafpeek browser-app --share <Windows address>:8772 --network`, plugins read the game, and the
plugins' page opens from the Windows PC at the Mac's address.

## References

- leafpeek/host/quiet_server.py (`own_host`, `own_post`), leafpeek/tools/browser_share.py, leafpeek/tools/browser_app.py,
  leafpeek/host/web_page.py.
- The localhost item (2026-12-17), which added `localhost` and checks Host and Origin together.
