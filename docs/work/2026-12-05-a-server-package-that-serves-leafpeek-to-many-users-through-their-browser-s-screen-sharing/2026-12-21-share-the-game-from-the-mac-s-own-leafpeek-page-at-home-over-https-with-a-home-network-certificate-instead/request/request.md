# Share the game from the Mac's own LeafPeek page at home, over HTTPS with a home-network certificate, instead of browser-share on the game PC

Today, to read the game on the Mac, the player runs `leafpeek browser-share` on the game PC and shares the window from a page at
`http://127.0.0.1:8772` there; the Mac's page (`browser-app`, `http://192.168.84.62:8770`) only shows what LeafPeek reads. The owner
wants the share button on the Mac's page itself: one page, opened from the game PC, that both shares the game and shows the results.

Why it is not so today: Chrome offers `getDisplayMedia` (screen sharing) only to a secure page, meaning HTTPS or localhost.
`http://192.168.84.62:8770` is neither.

## What the owner said

- 2026-12-19 17:38: "I just realized something. Why isn't the "share window" control in the server's web UI at `http://192.168.84.62:8770/#/`? Why is it localhost?"
- 2026-12-21: "Also, whatever happened to doing the screen sharing from the web server UI itself instead of a localhost address?"
- Offered three ways by the Windows session: (1) a link on the Mac's page to 127.0.0.1:8772; (2) the Mac's page over HTTPS with a
  certificate made for the home network (a tool such as mkcert), each computer trusting it once, the share button on the Mac's
  page, and no browser-share on the game PC; (3) wait for the server. The owner: "Yes, #2 is ideal".

## Points for the spec (from the Windows session)

- **What gets installed.** Which certificate tool, and whether it is a new package or program. The owner agreed to the approach,
  but name exactly what is installed and ask before adding it (design section 2, the dependency rule).
- **The sharing code moves** from `browser_share.html`'s worker into the browser-app page. Its pace (the faster-share item's
  reader-asks, and the away-pace item) then runs inside one page, with no relay between.
- **Security (design section 2).** The HTTPS page now accepts pictures from the home network: keep "only addresses the user typed"
  (`--network`), or say how sharing is limited without a password. The certificate's private key stays on the Mac, outside the
  repository. Plain steps for trusting the certificate on Windows and on the Mac.
- **What stays.** `browser-share` keeps working until the new way is checked, so the owner is never without a share. Update
  docs/compatibility.md and docs/displays.md.
- **A rehearsal for the server.** It tries the planned server's "share and see on one HTTPS site"; note what carries over to server
  parts 3 to 7.
- The Windows session can check it once built: trust the certificate in Chrome there, then share the game from the Mac's page.
  Checks that need the owner playing become collection tasks.

## Origin

The owner's questions of 2026-12-19 and 2026-12-21, and choice of 2026-12-21, through the Windows session ("Test suite speedup round 1").

## References

- Blocked by `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-21-the-browser-share-sends-pictures-as-fast-as-the-reader-keeps-up-instead-of-a-fixed-two-a-second`
  (at implement): it is rewriting the share page's worker and pace now, through the browser-share relay; this item moves that
  code into one page, so it starts from the result rather than changing the same code at the same time. Its held-answer pacing
  and `PushInput`'s wait for the engine carry over to one page directly.
- `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-21-send-fewer-pictures-while-the-player-is-away-told-from-the-pictures-and-chrome-s-idle-detection-never-from`: its pace would run in this one page.
- `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-17-opt-in-home-network-listening-for-browser-share-and-browser-app-so-the-game-can-be-played-and-shared-on-one`
  (completed): today's home setup and its `--network` rule.
- The server plan, part 4 (sharing the game on the server's own page) and parts 3 to 7.
- `leafpeek/tools/browser_share.html`, `leafpeek/tools/browser_app.py`, docs/design.md section 2.
