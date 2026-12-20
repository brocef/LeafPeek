# The rest of the LeafPeek server, once the owner chooses how pictures are taken

## What and why

Build the rest of the LeafPeek server: parts 3 to 7 of the server epic's spec. A player opens the server's web page,
signs in, shares the game's window from their browser on that same page, and sees their plugins there, with nothing
installed on their computer. At most, they install the overlay beside the game.

The owner chose how pictures are taken on 2026-12-20: **players share the game from their browser, and LeafPeek reads
the browser's pictures**. No capture program for players. This was the choice this item waited for since 2026-12-05.
In chat, 2026-12-20, asked "Do you want me to record browser sharing as your choice on the server item, and plan the
server's remaining parts with the share control on the server's own page?", the owner answered "Yes."

It matches the owner's direction of 2026-12-15 (epic comments): "people typically won't want to install things on their
machine", so the recommended way is the web server through the browser, with only the overlay maybe installed
locally. It also matches what was built since: the readers now read the status bar, shops, item descriptions, map
names and gain messages from a browser's pictures, from a Mac and from Windows.

**The share control belongs on the server's page.** The owner, 2026-12-20: "I'm pretty sure that we had planned on
making the window sharing part of the LeafPeek server". On 2026-12-19 the owner asked: "Why isn't the "share window"
control in the server's web UI at `http://192.168.84.62:8770/#/`? Why is it localhost?" Today the share is a separate
development program (`leafpeek browser-share`) whose page opens only on the computer that runs the game. On the
server, the player shares on the same page where the plugins are, and that page is HTTPS, which is what browsers
require for screen sharing.

## Product changes

- Players can use LeafPeek from a desktop browser without installing Python or LeafPeek: sign in, share the game's
  window on the server's page, and see their plugins' panels there.
- What their plugins keep, their plugin choices and the items they taught LeafPeek are kept between visits, and are
  deleted with their account.
- Players may agree to keep pictures of moments LeafPeek could not read, see them, and delete them.
- Operators, the owner first, can run a server from the repository with documented settings and a container.
- The overlay installed on a player's computer can connect to their session on the server (the plugin-architecture
  item's part C needs this item's connection, pairing and pages).
- `leafpeek browser-share` and `browser-app` stay as development tools; the server does not need them.

## Out of scope

- The look of the server's pages: sign-in, share, queue, session ending and account. They are the web redesign's
  item "The server's pages: sign in, share the game, waiting queue, session ending and account", built from the same
  components as the local web app. This item gives them what they show and do.
- Running the owner's public server cheaply: hosting choice, cost, the user limit's value and the waiting queue's rules.
  They are the item "A free public LeafPeek server paid for by the owner, with a user limit and a waiting queue".
  Assumption: this item provides the limit as a setting and the "server is full" behaviour; the queue builds on it.
- What the epic's spec leaves out: payments, phones and tablets, several server machines, plugins players upload,
  milestone 4's capture agent, chat reading.
- A capture program for players.

## Constraints

- The epic spec's design, acceptance criteria and owner's decisions stand unless the spec of this item changes them
  and says why: Discord sign-in first, React pages and no plain HTML pages, no HTML from plugins, one running core per
  account, kept pictures for 30 days and 50 a day, Windows from the start.
- Design section 2's rules apply unchanged: nothing reaches or sends anything to the game; the server learns about
  the game only from the pictures the player chooses to share.
- Requirements other items left here (comments on this item): the share page sends the kind of share it got
  (`displaySurface`) and asks for at most 8192 × 8192; the pages say "LeafPeek cannot see the game" while the status
  bar is not read during a share; the server tells LeafPeek which system the player's browser runs on, so Windows
  players are read with Windows letters; the overlay's WebSocket, pairing, overlay list, `/settings` and `/logs`;
  the npm workspace layout of the web redesign (`server/` a workspace beside `web/library`).
- New dependencies, and anything in `leafpeek/platform/`, wait for the owner before they are merged (standing rule).
- Assumption (no owner to ask while this is written): the size of the work is the epic's parts 3 to 7, too large for
  one item. Spec settles the design for all of them; the plan splits them into child items.

## References

- `../spec/spec.md` (the epic's spec): the design, criteria, parts 3 to 7 and the owner's decisions; the base for this
  item's spec.
- `../spec/browser-capture-findings.md`: what was measured about browser pictures.
- This item's comments, 2026-12-08 to 2026-12-19: what the overlay, plugin-architecture, web redesign and font-set
  items need from it.
- The epic's comments of 2026-12-15 (owner's direction: web first) and 2026-12-16 (workspace layout, view messages,
  rendering ages and clocks in Next.js).
- `docs/displays.md`, "Sharing the game once" and "On the home network": today's development share, and why its page
  stays on the computer that runs the game.
- The web redesign's spec and mockups (`sign-in.html`, `share.html`, `queue.html`), and its item for the server's pages.
- The public server item, for the limit and queue it will build on.
- Owner's reference material: asked in chat; none provided beyond the above.

## Added 2026-12-05

The owner decided that the web app is React and that there are no plain HTML pages (epic spec, "Decisions confirmed
by the owner"). This part therefore also replaces and removes `leafpeek/host/web/panel.html` (by a React panel
component; `Host.page()` then answers only for plugins that bring their own page, and `docs/displays.md` and
`examples/web_page.py` change with it) and `leafpeek/tools/browser_check.html` with its command (by a page of the
server that does the same check).
