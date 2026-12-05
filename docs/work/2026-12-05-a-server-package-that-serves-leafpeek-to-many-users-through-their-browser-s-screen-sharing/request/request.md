# A server package that serves LeafPeek to many users through their browser's screen sharing

## What and why

Add a second package to this repository: a web application, the LeafPeek server, that serves LeafPeek to
users who run nothing but a web browser. A user signs in, shares their screen with the web app, and sees the web
pages of the plugins that run for them (such as the Progression Tracker), just as they now see them on the overlay
or on the local web page.

The core serves one player and one game. The server must serve many users at once, each with their own core and
plugins.

Why: today a player has to install and run LeafPeek on the computer that runs the game. A server lets anyone use the
plugins from a browser.

## Product changes

- New: a web app where users sign in with an account, share the game's screen, and see their plugins' pages.
- New: accounts from the start, so a user's settings, plugin choices and session history are kept between visits.
- New: users can choose to let the server keep their pictures (for example, to improve reading or to find
  problems). Without that consent, pictures are not kept.
- New: the project owner will run one public instance, and others can host their own. So the server needs
  settings and documentation for whoever runs it.
- Changed: docs/design.md section 12 says LeafPeek "does not provide the web application". That decision
  (2026-12-03) is reversed: this repository will provide one. The core stays usable without it, as now.

## Out of scope

- Payments: the software is free to use.
- Phones and tablets: users are always on desktop computers.

## Constraints

- The rules of design section 2 still hold: the server only reads pictures that the user shares. It sends
  nothing to the game and reads nothing else from the player's computer.
- Pictures show other players' names and chat. They may be kept only with the user's consent, and that needs rules
  for how long they are kept, who can see them, and how a user deletes them.
- The first version needs to handle a handful of users at once (under 20), each with a core that reads about 4
  pictures a second.
- Frames must stay lossless (design section 5.5): the browser has to send still pictures in a lossless format, not
  its video stream.
- It must run both as the owner's public service and when others host it.
- The project owner expects this to need a great deal of planning. It is larger than one item, and the spec should
  split it into parts. For example: frames from the browser, running many cores, accounts, showing plugin pages,
  and kept pictures.

## References

- docs/design.md sections 5.5 (frames pushed by an embedding application; lossless frames from a browser), 12.2
  (embedding application) and 12 ("The parts and where they run") — what the core already allows for.
- docs/displays.md — how displays other than the overlay show the plugins.
- leafpeek.work/2026-12-01-milestone-4-frames-from-elsewhere — at request. It plans frame streams,
  engine.submit and frame rates for hosted services, which overlap with this.
- Asked for other reference material on 2026-12-05; none provided.

## Added 2026-12-05

From the project owner in chat, after the request was written: the server is a TypeScript app with a Next.js
server, like the owner's other projects.

The core and the plugins are written in Python, so the server cannot run them inside its own process. Design
section 12 already has the parts exchange JSON messages, so a TypeScript server can talk to cores that run as
separate Python processes. The spec has to decide how they are started and how they connect.
