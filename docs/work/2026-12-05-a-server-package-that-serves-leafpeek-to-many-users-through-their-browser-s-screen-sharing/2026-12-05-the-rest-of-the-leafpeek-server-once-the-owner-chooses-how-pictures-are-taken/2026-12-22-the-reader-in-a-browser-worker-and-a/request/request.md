# The reader in a browser worker, and a small page for it

## What and why
This part joins the driven host (child 2) and the files (child 3) in a worker, a program of the page with a thread of its own. It is part of LeafPeek's library, so any
developer can use it. A small page without the official web app shows that it stands alone.

## Product changes
New: a developer runs LeafPeek's reader in a web page of their own (`apps/reader-in-browser`).

## In
- The worker, under the policy of the spec's section 10; its messages (section 5, "Page and reader"); its `Connection` in `web/library/src/connection/`.
- The pace of section 7: the newest picture, half a second or 1.5 times the usual reading time, the three sentences, and the log's line each minute.
- The small page, given out by any web server, with a guide for developers.

## Out of scope
Choosing the game's window (child 6); the official web app (children 5 and 7); saving (child 9), so this reader forgets everything at its end; a player's own plugins (child 19).

## What must hold
The parent's criteria 7, 8 and 29, and the reader's half of 26.

## Its own spec settles
- The exact form of each message, and which of them children 7, 9 and 10 add.
- The interface beside the `Connection` for loading, the share, places and saving: what the library offers in general words, without naming the site.
- How the page learns that the reader no longer answers, on which child 7 builds "Start the reader again".
- Where the small page lies in the repository, and how the two hours of criterion 8 are tested without holding up each test run.

## Constraints
- Nothing here names or uses `official-web-app/`. The pace comes from arriving pictures, never from a timer of the page.
- Tests take pictures from files or a canvas: nothing captures a screen, a window or a tab.
- No player's name and no picture of the game goes into the repository. The kept pictures of criterion 8 stay in the data folder.
- Documents: `docs/displays.md` (the messages, and the guide), `docs/design.md` (sections 5.5 and 12), `docs/compatibility.md` if a limit of a reader shows, a release note for developers.

## References
- The parent's spec, `../spec/spec.md`, sections 2, 5, 7 and 10.
- `docs/displays.md`: the view and the messages that these carry on.
