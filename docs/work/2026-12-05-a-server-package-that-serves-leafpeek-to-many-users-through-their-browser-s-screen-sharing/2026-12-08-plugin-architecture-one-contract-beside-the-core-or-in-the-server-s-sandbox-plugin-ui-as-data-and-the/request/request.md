# Plugin architecture: one contract beside the core or in the server's sandbox, plugin UI as data, and the overlay as a client of the server

Requested by the project owner on 2026-12-08, in chat.

## What and why

The owner wants the only web UI to be the Next.js server's, and the only other UI the overlay on the game, which may
not be running at all. Plugins today are a program beside the core (any language, `plugin.yaml`'s `command`), and
some bring their own HTML page (`web/index.html`, as the Market Analyzer does), which breaks the owner's decision of
2026-12-05 that there are no plain HTML pages. The owner found the idea of two kinds of plugin (Python in the core,
Node.js/Next.js on the server) problematic and asked for new approaches.

The owner's soft requirements, "subject to change":

- Players use whichever plugins they want; none is required.
- Plugins run apart from the core, so that one plugin's data, speed or faults cannot affect the core or another plugin.
- Web-only plugins: someone writes a plugin in JavaScript and it works with an unchanged core, even on a core service
  run by someone else, which the player does not control. Such a plugin cannot use the player's computer or its
  programs.
- The smallest setup: the player runs only the overlay on their computer; everything else runs on a web service. This
  also helps a player whose computer is slow.

## The owner's answers (2026-12-08)

1. Plugins use only what the core already reads; no one adds readers (the code that turns pictures into values) from
   outside the project.
2. The smallest setup (only the overlay on the player's computer) is in the first version.
3. Plugins on the server can draw on the overlay. The story: "a user goes to the website, shares their MapleStory
   window with the website, and runs the overlay program. Then they get an overlay running with the data from the
   core running on that web service."

## Product changes

- One kind of plugin, which runs either beside the core or in the server's sandbox.
- A plugin's UI is data that the Next.js app and the overlay draw; plugins ship no HTML.
- The overlay program connects to a player's session on a LeafPeek server.
- Players can add their own JavaScript plugins on a server.

## Assumptions (made without asking)

- The pictures come from the browser's screen sharing (the owner's story), so the overlay captures nothing. This
  settles the choice the held part has waited on since 2026-12-05: readers that tolerate a browser's pictures.
- Players' own plugins are designed now but may come in a later part than the overlay connection.

## Added 2026-12-08 and 2026-12-15

The owner's decisions after spec review round 1 (2026-12-08, in chat) and of 2026-12-15 (comments on this item and the
server epic) amend this request:

- Players' own plugins are postponed: the fourth product change ("Players can add their own JavaScript plugins on a
  server") and the sandbox half of the first are out of the first version. Every plugin runs beside the core.
- Windows is supported from the start; Chrome's sharing on Windows is assumed to work as on the Mac, and the owner's
  check there no longer blocks this item.
- Deployment is web-first: the recommended ways are the web app alone or with only the overlay installed; the all-local
  install stays for players who share nothing and for developers.
